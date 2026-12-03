from hosting import session
from itertools import combinations
from pathlib import Path
import sys,json,re
OUT=Path(__file__).resolve().parent
root=Path(sys.argv[1])
moves="RRLLLRRL"
def expected():
    bad=[]
    for left in combinations(range(8),4):
        word=''.join("L" if i in left else "R" for i in range(8))
        first=iter([3,4,5,6]);second=iter([7,0,1,2])
        order=[next(first if ch=="L" else second)%2 for ch in word]
        pairs=[order[i]==order[i+1] for i in range(0,8,2)]
        if any(pairs):
            bad.append((sum(a!=b for a,b in zip(word,moves)),word,pairs.index(True)+1))
    return len(bad),min(bad)
with session(root) as (browser,url):
    for width,height in [(1190,870),(320,680)]:
        moves="LLRRRRLL" if width==1190 else "RRLLLRRL"
        page=browser.new_page(viewport=dict(width=width,height=height))
        problems=[];page.on("pageerror",lambda err:problems.append(str(err)))
        page.goto(url)
        def act(key): page.locator('[data-a="'+key+'"]:visible').first.click()
        act("settings");page.locator("#k").select_option("2");page.locator("#cut").select_option("3");act("apply")
        for i in range(4): act("give")
        act("startmix")
        for m in moves: act(m)
        act("all")
        assert page.locator(".cluster.bad").count()==0
        slider=page.locator("#scrub");slider.scroll_into_view_if_needed();b=slider.bounding_box()
        y=b["y"]+b["height"]/2
        page.mouse.move(b["x"]+b["width"]-4,y);page.mouse.down();page.mouse.move(b["x"]+1,y,steps=38);page.mouse.up()
        assert slider.input_value()=="0" and page.locator(".mini").count()==0
        slider.press("ArrowRight");assert slider.input_value()=="1" and page.locator(".mini").count()==1
        page.locator("#file").set_input_files(dict(name="wrong.json",mimeType="application/json",buffer=b'{"format":"bad"}'))
        assert "未能打开" in page.locator("#notice").inner_text() and slider.input_value()=="1"
        act("rule-lift");act("find")
        text=page.locator("#certificate").inner_text()
        fails, (distance,word,index)=expected()
        assert all(k in text for k in [f"共 70 条",f"{fails} 条出现重复",f"改变 {distance} 手",f"第 {index} 组"]),text
        act("load-witness")
        with page.expect_download() as d: act("download")
        saved=json.loads(Path(d.value.path()).read_text())
        assert (saved["rule"],saved["moves"])==("lift",word)
        assert page.locator(".cluster.bad").count()>0
        page.evaluate('scrollTo(0,0)');page.screenshot(path=str(OUT/f"witness-{width}.png"))
        act("origin")
        with page.expect_download() as d: act("download")
        original=json.loads(Path(d.value.path()).read_text())
        assert original["rule"]=="deal" and original["moves"]==moves
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth") and not problems
        print(dict(width=width,source=moves,dragEnd=0,arrow=1,enumeration=text,witness=saved,restore=original,uncaught=problems))
        page.close()
