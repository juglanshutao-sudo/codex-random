"""Optional actual media playback probe using Playwright and installed Chromium."""
import argparse
import asyncio
import json
from pathlib import Path

from playwright.async_api import async_playwright


async def play(browser, path, cadence):
    page = await browser.new_page()
    await page.set_content('<input type="file"><button>Play</button><audio controls></audio>')
    await page.locator("input").set_input_files(path)
    await page.evaluate("""() => {
      const player = document.querySelector('audio');
      player.src = URL.createObjectURL(document.querySelector('input').files[0]);
      document.querySelector('button').onclick = async () => {
        window.ctx = new AudioContext();
        window.meter = ctx.createAnalyser();
        ctx.createMediaElementSource(player).connect(meter);
        meter.connect(ctx.destination);
        await ctx.resume();
        await player.play();
      };
    }""")
    await page.locator("button").click()
    await page.wait_for_function("document.querySelector('audio').currentTime > .6")
    async def reading():
        return await page.evaluate("""() => {
          const a = document.querySelector('audio');
          const b = new Float32Array(meter.fftSize);
          meter.getFloatTimeDomainData(b);
          return {seconds: +a.currentTime.toFixed(3),
                  rms: +Math.sqrt(b.reduce((s,v) => s + v*v, 0)/b.length).toFixed(5)};
        }""")
    opening = await reading()
    await page.evaluate("document.querySelector('audio').pause()")
    assert await page.locator("audio").evaluate("a => a.paused")
    await page.locator("audio").evaluate("(a,t) => {a.currentTime=t; return a.play()}", cadence/2)
    await page.wait_for_function("v => document.querySelector('audio').currentTime > v", arg=cadence/2+.15)
    middle = await reading()
    await page.locator("audio").evaluate("(a,t) => {a.currentTime=t}", cadence-.45)
    await page.wait_for_function("v => document.querySelector('audio').currentTime > v", arg=cadence+.14)
    landing = await reading()
    await page.wait_for_function("document.querySelector('audio').ended")
    finished = await page.locator("audio").evaluate("a => ({duration:a.duration, ended:a.ended, error:a.error})")
    assert all(p["rms"] > .001 for p in (opening, middle, landing)), (path, opening, middle, landing)
    await page.close()
    return dict(file=path.name, opening=opening, midpoint=middle, cadence=landing, **finished)


async def main():
    p = argparse.ArgumentParser()
    p.add_argument("takes", type=Path, help="directory containing the three rendered takes")
    p.add_argument("--chromium", default="/usr/bin/chromium")
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=args.chromium)
        results = []
        for name in ("bobbin", "undertow", "afterlight"):
            take = args.takes / name
            cadence = json.loads((take/"score.json").read_text())["clock_seconds"]
            for path in (take/"audio.wav", root/"listen"/f"{name}.mp3"):
                results.append(dict(movement=name, **await play(browser, path, cadence)))
        version = browser.version
        await browser.close()
    print(json.dumps(dict(chromium=version, sink="headless Web Audio graph, no physical device", runs=results), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
