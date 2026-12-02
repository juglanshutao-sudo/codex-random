"""Exercise the published controls, persistence, import and the complete campaign."""
from pathlib import Path
from tempfile import TemporaryDirectory
from json import loads
from playwright.sync_api import sync_playwright, expect
from localweb import local_site

root=Path(__file__).resolve().parents[1]
record=loads((root/"demo/campaign.json").read_text())
actions=record["events"]
with local_site(root) as url, sync_playwright() as pw, TemporaryDirectory() as temp:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1150,"height":920},reduced_motion="reduce")
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    page.get_by_role("button",name="Field guide").click()
    assert page.get_by_role("dialog").is_visible()
    page.keyboard.press("Escape")
    page.get_by_role("button",name="Campaign").click()
    page.locator("#newseed").fill(record["seed"])
    page.get_by_role("button",name="Start campaign").click()
    assert record["seed"] in page.locator("#seedfoot").inner_text()
    for i,action in enumerate(actions):
        k,a=action["kind"],action["arg"]
        if k=="scan":
            page.locator(f"[data-filter='{a}']").click()
            page.get_by_role("button",name="Scan next grain").click()
        elif k=="assay":
            page.locator(f"[data-assay='{a}']").click()
        elif k=="file":
            page.locator(f"[data-profile='{a}']").click()
            page.locator("#file").click()
            page.locator("#commit").click()
        else:
            page.locator("#advance").click()
        if i==4:
            rows=page.locator("#log").inner_text()
            page.reload()
            assert page.locator("#log").inner_text()==rows
    page.locator("#advance").click()
    assert len(page.locator("#modal li").all())==3
    print("Completed",len(actions),"game actions including lenses, retroactive assays, candidate commitments and case advancement.")
    print(page.locator("#modal").inner_text().strip())
    page.locator("#openmenu").click()
    with page.expect_download() as transfer:
        page.locator("#export").click()
    saved=Path(temp)/"export.json"
    transfer.value.save_as(str(saved))
    assert loads(saved.read_text())==record
    page.locator("#importer").set_input_files(str(saved))
    assert page.locator("#replaybar").is_visible()
    prior_lens=0
    for event in actions:
        page.locator("#step").click()
        if event["kind"]=="advance": prior_lens=0
        if event["kind"]=="scan": prior_lens=event["arg"]
        assert page.locator(f"[data-filter='{prior_lens}']").get_attribute("aria-pressed")=="true"
    assert page.locator("#step").is_disabled()
    page.locator("#back").click()
    assert not page.locator("#step").is_disabled()
    page.locator("#exit").click()
    assert page.locator("#advance").is_enabled()
    page.locator("#runmenu").click()
    page.locator("#importer").set_input_files({"name":"invalid.json","mimeType":"application/json","buffer":b'{"version":99}'})
    expect(page.locator("#error")).to_contain_text("could not be opened")
    assert not errors,errors
    print("Local save restored after reload, JSON export round-tripped, read-only record rewound and stepped to EOF, invalid import rejected.")
    print(browser.version)
    browser.close()
