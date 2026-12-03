"""Reproduce the independent reviewer's D4 check in an interactive browser."""
import json
import shutil
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8712/'
out=Path(sys.argv[2]) if len(sys.argv)>2 else None
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1360,'height':900})
    p.goto(url);p.locator('#scene').focus()
    for _ in range(2):p.keyboard.press('ArrowRight')
    prior=p.locator('#message').inner_text()
    now=p.locator('#forecast').inner_text()
    assert '第 02 拍回执 · D4 · 东南 石柱1 → 南 石柱2' in prior,prior
    assert '第 03 拍原地等候预测 · D4 · 南 石柱2 → 西南 无遮阴 · 下拍曝光' in now,now
    assert p.locator('#now').inner_text()=='↓ 南'
    assert p.locator('#next').inner_text()=='↙ 西南'
    if out:
        out.mkdir(exist_ok=True,parents=True)
        p.screenshot(path=out/'turn-clock.png')
    p.reload();assert p.locator('#forecast').inner_text()==now
    p.locator('[data-act=W]').click()
    failure=p.locator('#message').inner_text()
    assert '第 03 拍回执 · D4 · 南 石柱2 → 西南 无遮阴' in failure
    assert '第 03 拍结算' in p.locator('#forecast').inner_text()
    p.locator('#logBtn').click();film=p.locator('#frameText').inner_text()
    assert '第 03 拍回执' in film and '南 石柱2 → 西南 无遮阴 · 下拍曝光' in film
    p.locator('#log .close').click();p.locator('#undo').click()
    assert p.locator('#forecast').inner_text()==now
    b.close()
result={'atD4':{'receipt':prior,'currentWaitForecast':now},'committed':failure,'replay':film,'restoredAfterUndo':True}
if out:(out/'turn-clock.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False))
