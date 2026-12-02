"""Test the generated file offline using Playwright Firefox; save real viewport captures."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from build import HERE, collect, render


def verify(captures):
    data=collect()
    assert render(data)==(HERE/"index.html").read_text()
    for row in data:
        for field in ("demo","readme","review","source","media"):
            if field in row:
                target=(HERE/row[field]).resolve()
                assert target.is_file(),target
    print(f"Deterministic output matches {len(data)} canonical records and all asset paths exist.")
    with sync_playwright() as pw:
        browser=pw.firefox.launch()
        context=browser.new_context(viewport={"width":1280,"height":880},offline=True,reduced_motion="reduce")
        page=context.new_page()
        errors=[];net=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.on("request",lambda r:net.append(r.url) if urlsplit(r.url).scheme in ("http","https") else None)
        page.goto((HERE/"index.html").as_uri())
        page.wait_for_function("document.querySelector('#media img')?.naturalWidth>0")
        assert page.locator('#slot').inner_text()=="P09"
        page.screenshot(path=HERE/"evidence"/f"{captures}-desktop.png")
        # Every source can be selected from the actual catalogue and media decodes offline.
        for row in data:
            print("Checking",row["slot"],row["kind"], flush=True)
            page.locator(f'.item[data-id="{row["slot"]}"]').click()
            assert page.locator('#official').inner_text()==row["title"]
            assert page.locator('#command').inner_text()==row["run"]
            for elm in ('readme','review','demo','source'):
                assert page.locator('#'+elm).get_attribute('href')==row[elm]
            if row["kind"]=="image":
                page.wait_for_function("document.querySelector('#media img')?.naturalWidth>0")
            elif row["kind"]=="audio":
                page.wait_for_function("document.querySelector('audio')?.readyState >= 1")
                secs=page.locator('audio').evaluate("a=>a.duration")
                assert abs(secs-row['audio']['seconds'])<.05
                player=page.locator("audio")
                player.evaluate("a=>{a.currentTime=Math.min(1,a.duration/2);}")
                page.wait_for_function("document.querySelector('audio')?.currentTime>=0.9")
                print("Offline native WAV metadata and seek:",round(secs,2),"seconds.")
            else:
                assert page.locator('#media pre').inner_text()==row['sample']
        page.locator('#category').select_option("完整游戏")
        assert page.locator('.item').count()==sum(r['category']=="完整游戏" for r in data)
        page.locator('#query').fill('找不到的样本')
        assert page.locator('#nothing').is_visible()
        page.locator('#reset').click();assert page.locator('.item').count()==len(data)
        page.locator('#query').fill('双曲镜盘');assert page.locator('.item').count()==1
        page.locator('#query').fill('');page.locator('.item').first.focus()
        page.keyboard.press('End');page.keyboard.press('Enter')
        assert page.locator('#slot').inner_text()==page.locator('.item').last.get_attribute('data-id')
        page.reload(); assert page.locator('#slot').inner_text()==page.locator('.item').last.get_attribute('data-id')
        # Real file navigation, including one project page and return.
        page.goto((HERE/'index.html').as_uri()+'#P09');page.locator('#demo').click()
        assert 'mirror-disk' in page.url;assert page.locator('canvas,svg').count()>0
        page.go_back();assert page.locator('#slot').inner_text()=="P09"
        if any(row['slot']=='P16' for row in data):
            page.goto((HERE/'index.html').as_uri()+'#P16')
            page.locator('#demo').click()
            assert page.url.endswith('/offline.html') and 'Island After' in page.title()
            assert page.get_by_role('button').count()>0
            page.go_back()
            assert page.locator('#slot').inner_text()=='P16'
            page.goto((HERE/'index.html').as_uri()+'#P09')
        page.set_viewport_size({"width":390,"height":844})
        page.wait_for_function("document.querySelector('#media img')?.naturalWidth>0")
        page.screenshot(path=HERE/'evidence'/f'{captures}-mobile.png')
        page.locator('#toggle').click()
        page.screenshot(path=HERE/'evidence'/f'{captures}-mobile-picker.png')
        page.locator('#query').fill('Kayles')
        page.locator('.item').click();assert page.locator('#slot').inner_text()=='P10'
        assert page.locator('#toggle').get_attribute('aria-expanded')=="false"
        for width in (320,390,640,820,1280):
            page.set_viewport_size({'width':width,'height':800})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
        assert not errors, errors
        assert not net,net
        print("Firefox file:// in offline context: every row, local media, direct local games and back, Chinese/English search, category, clear, keyboard End/Enter, deep link/reload, compact picker and 320–1280 px fit passed.")
        print("External HTTP(S) requests:",len(net),"Uncaught page errors:",len(errors))
        browser.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--captures',default='final')
    verify(parser.parse_args().captures)
