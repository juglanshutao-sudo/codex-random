from hosting import session
from pathlib import Path
from itertools import permutations
from collections import Counter
from array import array
import sys,io,wave,json,hashlib
root=Path(sys.argv[1]); out=Path(__file__).resolve().parent
def decode(raw):
    with wave.open(io.BytesIO(raw)) as fp:
        assert (fp.getnchannels(),fp.getframerate(),fp.getsampwidth())==(2,24000,2)
        n=fp.getnframes();pcm=array("h",fp.readframes(n))
        return n, max(map(abs,pcm)),hashlib.sha256(pcm).hexdigest()
with session(root) as (browser,url):
    p=browser.new_page(viewport=dict(width=1160,height=820))
    problems=[];p.on("pageerror",lambda exc:problems.append(str(exc)))
    p.goto(url)
    def txt(key):return p.locator("#"+key).inner_text()
    def dl(key):
        with p.expect_download() as d: p.locator("#"+key).click()
        return Path(d.value.path()).read_bytes()
    p.locator("#loops").select_option("1");p.locator("#play").click()
    p.wait_for_function("document.querySelector('#play').textContent.includes('暂停')")
    before=decode(dl("audio"))
    mutes=p.locator(".track button")
    coverage=[]
    for idx in (3,0,2,1):
        mutes.nth(idx).click();coverage.append(txt("coverage"))
        assert "暂停" in txt("play")
    assert all(f"可听 {i} / 12" in t for i,t in zip((9,6,3,0),coverage))
    silent=decode(dl("audio"));assert silent[1]==0 and before[1]>0
    old=p.locator(".beat.live").inner_text()
    p.wait_for_function("old=>document.querySelector('.beat.live')?.textContent.trim()!==old",arg=old)
    mutes.nth(1).click();assert "暂停" in txt("play") and "可听 3 / 12" in txt("coverage")
    solo=decode(dl("audio"));assert solo[1]>0 and solo[2]!=before[2]
    for i,new in [(1,4),(2,7),(3,8)]: p.get_by_label(f"声部 {i+1} 入场").select_option(str(new))
    print("transport after phase edit",txt("play"))
    candidates=list(permutations(range(12),4));current=(0,4,7,8);locked=2
    def exact(t):return len({(q+b)%12 for q in (0,1,5) for b in t})==12
    allowed=[t for t in candidates if t[locked]==current[locked] and exact(t)]
    distance=min(sum(a!=b for a,b in zip(t,current)) for t in allowed)
    p.locator("#locked").select_option(str(locked));p.locator("#findRepair").click()
    assert f"最少移动 {distance} 个声部" in txt("repairResult")
    p.locator("#repairResult").scroll_into_view_if_needed()
    p.screenshot(path=str(out/"locked-repair.png"))
    p.locator("#applyRepair").click()
    phases=tuple(int(p.get_by_label(f"声部 {i+1} 入场").input_value()) for i in range(4))
    assert phases in allowed and sum(a!=b for a,b in zip(phases,current))==distance
    assert "总谱 12 / 12" in txt("coverage") and "可听 3 / 12" in txt("coverage")
    save=dl("save");p.locator("#piece").select_option("1")
    p.locator("#file").set_input_files(dict(name="take.json",mimeType="application/json",buffer=save))
    p.wait_for_function("document.querySelector('#coverage').textContent.includes('可听 3 / 12')")
    assert all(int(p.get_by_label(f"声部 {i+1} 入场").input_value())==v for i,v in enumerate(phases))
    p.set_viewport_size(dict(width=320,height=690));p.locator(".gridscroll").evaluate("e=>e.scrollLeft=e.scrollWidth")
    p.locator(".beat").last.click();assert "格 11" in txt("readout")
    p.locator("#scoreTitle").scroll_into_view_if_needed();p.screenshot(path=str(out/"mobile-final-beat.png"))
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth") and not problems
    print(json.dumps(dict(coverage=coverage,original=before,silent=silent,solo=solo,
            tested_assignments=len(candidates),exact_locked_candidates=len(allowed),minimum=distance,
            original_phases=current,repaired=phases,readout=txt("readout"),browser=browser.version,errors=problems),ensure_ascii=False))
