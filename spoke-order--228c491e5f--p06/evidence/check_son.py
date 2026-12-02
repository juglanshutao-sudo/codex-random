"""Optional live, public manufacturer check. Requires Playwright and Chromium."""
import argparse
import json
import shutil
from urllib.parse import urlparse
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

URL = "https://nabendynamo.de/en/service/spoke-length/"
FORM = {"rim_diameter": "600", "pitch_diameter": "44", "pitch_diameter_left": "44",
        "flange_distance": "18", "flange_distance_left": "36", "spoke_number_input": "32",
        "crossing_number_input": "3"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
        page = browser.new_page()
        def fetch_vendor(route):
            # Use Python's system CA store. Fetch only same-origin application assets.
            url = route.request.url
            if urlparse(url).netloc != "nabendynamo.de" or route.request.resource_type not in {
                "document", "script", "stylesheet"
            }:
                route.abort()
                return
            with urlopen(url, timeout=20) as resp:
                route.fulfill(body=resp.read(), content_type=resp.headers.get_content_type())

        page.route("**/*", fetch_vendor)
        page.goto(URL, wait_until="domcontentloaded", timeout=45000)
        for field, value in FORM.items():
            page.locator("#" + field).fill(value, timeout=8000)
        page.locator("#calculate_spokes").click()
        values = {field: page.locator("#" + field).input_value() for field in
                  ["calculated_length", "calculated_length_left", "final_length", "final_length_left"]}
        print(json.dumps({"source": URL, "custom_hub_form": FORM, "vendor_display": values},
                         ensure_ascii=False, indent=2))
        browser.close()
    assert float(values["calculated_length_left"].replace(",", ".")) == 294.5
    assert float(values["calculated_length"].replace(",", ".")) == 292.8


if __name__ == "__main__":
    main()
