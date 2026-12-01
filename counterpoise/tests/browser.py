"""Run the standalone page offline with Python Playwright and system Chromium."""
import argparse
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


INDEX = Path(__file__).resolve().parents[1] / "index.html"
SVG = "{http://www.w3.org/2000/svg}"


def pivot(page):
    return float(page.locator("#pivot").input_value())


def select_arm(page, index):
    row = page.locator("#arm-list button").nth(index)
    row.click()
    expect(row).to_have_attribute("aria-pressed", "true")


def select_study(page, index, study):
    card = page.locator("#studies button").nth(index)
    card.click()
    expect(card).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#study-title")).to_have_text(study["title"])
    expect(page.locator("#arm-list button")).to_have_count(len(study["arms"]))


def drag_pivot(page, arm):
    pin = page.locator(f'#art [data-pivot="{arm["id"]}"][data-span-x]')
    pin.scroll_into_view_if_needed()
    x, y, end_x, end_y = pin.evaluate("""pin => {
        const matrix = pin.getScreenCTM();
        const start = new DOMPoint(0, 0).matrixTransform(matrix);
        const end = new DOMPoint(pin.dataset.spanX * 0.08,
            pin.dataset.spanY * 0.08).matrixTransform(matrix);
        return [start.x, start.y, end.x, end.y];
    }""")
    page.mouse.move(x, y)
    page.mouse.down()
    try:
        expect(pin).to_have_attribute("aria-pressed", "true")
        page.mouse.move(end_x, end_y, steps=5)
    finally:
        page.mouse.up()
    assert pivot(page) > arm["start"] + 2, "Dragging a suspension point must move its pivot"


def controls(page, studies):
    first, second, third = studies
    # Give the second piece an edit, then confirm resetting the first only resets that piece.
    select_study(page, 1, second)
    page.locator("#plus").click()
    saved_second = pivot(page)
    assert saved_second == round(second["arms"][0]["start"] + 0.1, 1)
    select_study(page, 2, third)
    select_arm(page, len(third["arms"]) - 1)
    select_study(page, 0, first)

    select_arm(page, 1)
    start = pivot(page)
    page.locator("#plus").click()
    assert pivot(page) == round(start + 0.1, 1)
    page.locator("#minus").click()
    assert pivot(page) == start
    slider = page.locator("#pivot")
    slider.press("ArrowLeft")
    assert pivot(page) == round(start - 0.1, 1)
    slider.press("End")
    assert pivot(page) == 90
    # A bound prevents movement but keyboard focus must still select the correct rod.
    select_arm(page, 0)
    other_pin = page.locator(f'#art [data-pivot="{first["arms"][1]["id"]}"]')
    other_pin.focus()
    other_pin.press("ArrowRight")
    expect(page.locator("#arm-list button").nth(1)).to_have_attribute("aria-pressed", "true")
    assert pivot(page) == 90
    slider.press("Home")
    assert pivot(page) == 10
    box = slider.bounding_box()
    slider.click(position={"x": box["width"] * 0.7, "y": box["height"] / 2})
    assert 55 < pivot(page) < 75, "The range track must respond to a pointer"
    page.locator("#reset").click()
    select_arm(page, 0)
    drag_pivot(page, first["arms"][1])
    edited = pivot(page)
    select_study(page, 1, second)
    select_arm(page, 0)
    assert pivot(page) == saved_second
    page.reload()
    select_study(page, 0, first)
    select_arm(page, 1)
    assert pivot(page) == edited, "The dragged pivot must survive switching pieces and reloading"
    page.locator("#reset").click()
    select_arm(page, 1)
    assert pivot(page) == start
    select_study(page, 1, second)
    select_arm(page, 0)
    assert pivot(page) == saved_second, "Reset only the active piece"
    select_study(page, 0, first)


def guides_and_manual(page):
    guides = page.locator("#guides")
    lines = page.locator("#art [stroke-dasharray]")
    assert lines.count() > 0
    guides.click()
    expect(guides).to_have_attribute("aria-pressed", "false")
    expect(lines).to_have_count(0)
    guides.click()
    assert lines.count() > 0

    manual = page.locator("#manual")
    for control in ("Escape", "button"):
        page.locator("#manual-open").click()
        expect(manual).to_be_visible()
        if control == "Escape":
            page.keyboard.press("Escape")
        else:
            page.locator("#manual-close").click()
        expect(manual).to_be_hidden()


def swap_and_balance(page, study):
    # Exchange weights across two different rods.
    a, b = [next(load["leaf"] for load in arm["loads"] if "leaf" in load)
            for arm in study["arms"][:2]]
    swap = page.locator("#swap")
    swap.click()
    buttons = page.locator("#slots button[data-slot]")
    expect(buttons).to_have_count(len(study["leaves"]))
    first = page.locator(f'#slots button[data-slot="{a}"]')
    first.click()
    expect(first).to_have_attribute("aria-pressed", "true")
    page.locator(f'#slots button[data-slot="{b}"]').click()
    for slot, leaf in ((a, b), (b, a)):
        expect(page.locator(f'#art [data-slot="{slot}"]')).to_have_attribute(
            "aria-label", re.compile(re.escape(study["leaves"][leaf]["name"])))
    if swap.get_attribute("aria-pressed") == "true":
        swap.click()

    # The unit-tested public model supplies target positions. Every edit still enters through the slider.
    solution = page.evaluate("""([study, a, b]) => {
        const model = MobileModel;
        let state = model.swap(study, model.initial(study), a, b);
        const readings = model.measure(study, state).arms;
        for (const arm of study.arms) state = model.setPivot(study, state, arm.id, readings[arm.id].center);
        return {state, measured: model.measure(study, state)};
    }""", [study, a, b])
    assert solution["measured"]["complete"]
    for i, arm in enumerate(study["arms"]):
        select_arm(page, i)
        value = solution["state"]["pivots"][arm["id"]]
        page.locator("#pivot").evaluate("""(input, value) => {
            input.value = value;
            input.dispatchEvent(new Event("input", {bubbles: true}));
        }""", value)
        assert pivot(page) == value
    expect(page.locator(".console")).to_have_class(re.compile(r"\bcomplete\b"))
    expect(page.locator("#progress-bars .ok")).to_have_count(len(study["arms"]))
    return solution


def exported_plate(page, study, solution):
    with page.expect_download() as event:
        page.locator("#export").click()
    download = event.value
    assert download.suggested_filename.lower().endswith(".svg")
    with TemporaryDirectory() as directory:
        target = Path(directory) / "plate.svg"
        download.save_as(target)
        sheet = ET.parse(target).getroot()
    assert sheet.tag == SVG + "svg"
    labels = [node.text for node in sheet.iter(SVG + "text")]
    count = len(study["arms"])
    assert study["title"] in labels and f"已平衡 {count} / {count}" in labels
    for arm in study["arms"]:
        reading = solution["measured"]["arms"][arm["id"]]
        value = solution["state"]["pivots"][arm["id"]]
        angle = round(reading["angle"], 2)
        sign = "−" if angle < 0 else "+" if angle > 0 else ""
        start = labels.index(arm["name"])
        assert labels[start + 1:start + 4] == [f"{value:.1f}%", f"{sign}{abs(angle):.2f}°", str(reading["mass"])]
    art = sheet.find(SVG + "svg")
    assert art is not None
    # The exported rods must preserve their current rotations, and the leaves their swapped shapes and colors.
    live_rods = page.locator('#art g[transform*="rotate("]').evaluate_all(
        "nodes => nodes.map(n => n.getAttribute('transform'))")
    printed_rods = [n.get("transform") for n in art.iter(SVG + "g") if "rotate(" in n.get("transform", "")]
    assert printed_rods == live_rods and len(printed_rods) == count
    live_faces = page.locator("#art [data-slot] path[fill]:not([fill=none])").evaluate_all(
        "paths => paths.map(p => [p.getAttribute('d'), p.getAttribute('fill')])")
    printed_faces = [[p.get("d"), p.get("fill")] for p in art.iter(SVG + "path") if p.get("fill") != "none"]
    assert printed_faces == live_faces and len(printed_faces) == len(study["leaves"])
    assert not list(art.iter(SVG + "text")), "Suspension-point labels leaked into the print"
    assert not list(sheet.iter(SVG + "script"))
    for node in sheet.iter():
        assert not any(k.startswith("data-") for k in node.attrib)
        assert "stroke-dasharray" not in node.attrib and "tabindex" not in node.attrib
        assert node.get("fill") != "transparent" and node.get("role") != "button"


def narrow_layout(page, studies):
    page.set_viewport_size({"width": 320, "height": 700})
    select_study(page, 2, studies[2])
    page.locator("#swap").click()
    expect(page.locator("#slots")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Horizontal overflow at 320px"
    expect(page.locator("#art")).to_be_visible()
    page.locator("#swap").click()
    select_arm(page, 3)
    page.locator("#plus").click()
    assert pivot(page) == round(studies[2]["arms"][3]["start"] + 0.1, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-origin", action="store_true", help=(
        "For managed browsers that block file URLs, serve the artifact bytes via an offline "
        "Playwright route at a local HTTP origin."
    ))
    args = parser.parse_args()
    url = "http://localhost/counterpoise/index.html" if args.local_origin else INDEX.as_uri()
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH", "/usr/bin/chromium"))
        context = browser.new_context(offline=True, service_workers="block", viewport={"width": 1280, "height": 850})
        page = context.new_page()
        page.set_default_timeout(5000)
        errors, requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
        context.on("request", lambda request: requests.append(request.url))
        if args.local_origin:
            context.route(url, lambda route: route.fulfill(path=INDEX, content_type="text/html;charset=utf-8"))
        page.goto(url)
        assert page.evaluate("navigator.onLine") is False
        studies = page.evaluate("MobileStudies")
        expect(page.locator("#studies button")).to_have_count(3)
        controls(page, studies)
        guides_and_manual(page)
        solution = swap_and_balance(page, studies[0])
        exported_plate(page, studies[0], solution)
        narrow_layout(page, studies)
        unexpected = [request_url for request_url in requests if request_url != url and not request_url.startswith(("blob:", "data:"))]
        assert not unexpected, f"External file or network requests: {unexpected}"
        assert not errors, f"Browser errors: {errors}"
        browser.close()
    mode = "intercepted local HTTP origin" if args.local_origin else "file URL"
    print(f"Passed offline Chromium checks ({mode}): controls, drag, swap, persistence, balance, SVG export, and 320px layout.")


if __name__ == "__main__":
    main()
