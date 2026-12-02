"""Re-record the original, in-memory demo page in Chromium. No remote server."""
import argparse
import asyncio
import json
from datetime import datetime, timedelta, timezone
import shutil
from pathlib import Path
from playwright.async_api import async_playwright

SEQUENTIAL = "for (const path of paths) await load(path);"
PARALLEL = "await Promise.all(paths.map(load));"


async def record(browser, output, name, operation):
    context = await browser.new_context(record_har_path=output / f"{name}.har",
                                        record_har_content="omit", service_workers="block")
    async def respond(route):
        if route.request.resource_type == "document":
            body = ('<title>Overlap Clock local sample</title><script>async function run(){'
                    'const paths=["/a","/b","/c"];'
                    'const load=async p=>await (await fetch(p)).text();'
                    + operation + 'document.title="Done";}run()</script>')
            await route.fulfill(content_type="text/html", body=body)
        else:
            await asyncio.sleep(0.10)
            await route.fulfill(content_type="text/plain", body="demo")
    await context.route("**/*", respond)
    page = await context.new_page()
    await page.goto("https://sample.invalid/")
    await page.wait_for_function('document.title === "Done"')
    # Read the browser Performance Timeline for these very same requests.
    timings = await page.evaluate("""() => ({
        origin: performance.timeOrigin,
        entries: [...performance.getEntriesByType('navigation'), ...performance.getEntriesByType('resource')]
          .filter(e => e.entryType === 'navigation' || e.initiatorType === 'fetch')
          .map(e => ({start: e.startTime, duration: e.duration}))
    })""")
    await context.close()
    entries = []
    for event in timings["entries"]:
        stamp = datetime.fromtimestamp(timings["origin"] / 1000, timezone.utc)
        stamp += timedelta(milliseconds=event["start"])
        entries.append(dict(startedDateTime=stamp.isoformat(), time=event["duration"]))
    log = dict(version="1.2", creator=dict(name="Overlap Clock Performance Timeline projection", version="1"),
               entries=entries)
    (output / f"{name}-timeline.har").write_text(json.dumps({"log":log}, indent=2) + "\n")


async def main(output):
    output.mkdir(parents=True, exist_ok=False)
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=shutil.which("chromium"),
                                          args=["--no-sandbox"])
        print("Chromium", browser.version)
        await record(browser, output, "sequential", SEQUENTIAL)
        await record(browser, output, "parallel", PARALLEL)
        await browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for capture files")
    asyncio.run(main(parser.parse_args().output))
