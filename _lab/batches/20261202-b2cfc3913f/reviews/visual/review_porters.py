"""Test shadow receipts, independent action replay and desktop/mobile controls."""
import json
import subprocess
from pathlib import Path

VECTORS=[(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)]
MOVES={"U":(0,-1),"R":(1,0),"D":(0,1),"L":(-1,0),"W":(0,0)}

def frames_for(yard, actions):
    rows=yard["rows"];width=len(rows[0]);height=len(rows)
    def inside(p): return 0<=p[0]<width and 0<=p[1]<height
    def cell(p):return rows[p[1]][p[0]]
    start=next((x,y) for y,row in enumerate(rows) for x,v in enumerate(row) if v=="S")
    posts=[(x,y) for x,y,h,m in yard["posts"]];phase=yard["phase"];pos=start;frames=[]
    def sources(p,phase):
        out=["roof"] if cell(p) in "SaG" else []
        dx,dy=VECTORS[phase]
        for idx,(ox,oy) in enumerate(posts):
            for step in range(1,yard["posts"][idx][2]+1):
                q=(ox+step*dx,oy+step*dy)
                if not inside(q) or cell(q)=="#" or q in posts:break
                if q==p:out.append(idx)
        return out
    for a in actions:
        dx,dy=MOVES[a];pos=(pos[0]+dx,pos[1]+dy)
        assert inside(pos) and cell(pos)!="#"
        pushed=-1
        if pos in posts:
            pushed=posts.index(pos)
            assert yard["posts"][pushed][3]
            dest=(pos[0]+dx,pos[1]+dy)
            assert inside(dest) and cell(dest) not in "#G" and dest not in posts
            posts[pushed]=dest
        after_phase=(phase+1)%8;now=sources(pos,phase);nxt=sources(pos,after_phase)
        kind="exposed-now" if not now else "exposed-next" if not nxt else "won" if cell(pos)=="G" else "safe"
        frames.append({"kind":kind,"after":{"p":pos[1]*width+pos[0],"phase":after_phase,"posts":[y*width+x for x,y in posts]},"nowShade":now,"nextShade":nxt,"pushed":pushed,"phase":phase,"action":a})
        phase=after_phase
    return frames

def review(browser,context,page,project,temp,out):
    info={}
    def txt(id):return page.locator("#"+id).inner_text()
    def click(id):page.locator("#"+id).click()
    def act(a):page.locator(f'[data-act="{a}"]').click()
    def grab(path):
        with page.expect_download() as pending:click("download")
        pending.value.save_as(path);return json.loads(path.read_text())
    levels=json.loads((project/"levels.mjs").read_text().split("=",1)[1].strip().rstrip(";"))
    solutions=json.loads((project/"evidence/solutions.json").read_text())
    click("rulesBtn");assert "移动带轮橙柱" in txt("rules");page.keyboard.press("Escape")
    act("R");act("R")
    info["after_two_right"]=[txt(i) for i in ("beat","now","next","message")]
    page.screenshot(path=out/"turn-boundary.png")
    act("W")
    info["wait_result"]=txt("message")
    assert "下拍曝光" in info["wait_result"]
    click("logBtn");failed=grab(temp/"failed.json")
    assert failed["frames"]==frames_for(levels[0],"RRW")
    page.locator("#log .close").click();click("undo")
    assert txt("beat")=="行动 02 拍"
    page.reload();assert txt("beat")=="行动 02 拍"
    click("restart")
    for k,item in enumerate(solutions):
        page.locator("#yards").select_option(str(k))
        for ch in item["path"]:act(ch)
        assert "已送达" in txt("message")
        click("logBtn");result=grab(temp/f"yard-{k+1}.json")
        assert result["frames"]==frames_for(levels[k],item["path"])
        click("back");info[f"yard_{k+1}"]=[result["actions"],result["ending"],txt("frame")]
        click("forth");page.locator("#log .close").click()
    assert txt("count")=="06 / 06"
    page.reload();assert txt("count")=="06 / 06"
    click("restart");click("logBtn");click("best")
    best=grab(out/"final-run.json")
    assert best["actions"]==solutions[-1]["path"] and best["ending"]=="won"
    cli=subprocess.run(["node","replay.mjs",str((out/"final-run.json").resolve())],cwd=project,text=True,capture_output=True)
    assert cli.returncode==0,cli.stderr
    info["last_best_cli"]=cli.stdout.splitlines()[-1]
    altered={**best,"ending":"exposed-now"}
    bad=temp/"wrong-ending.json";bad.write_text(json.dumps(altered))
    wrong=subprocess.run(["node","replay.mjs",str(bad)],cwd=project,text=True,capture_output=True)
    assert wrong.returncode!=0
    info["bad_ending"]=wrong.stderr.strip()
    phone=browser.new_context(viewport={"width":360,"height":740},is_mobile=True,has_touch=True)
    m=phone.new_page();m.goto(page.url+"demo.html")
    m.locator("#yards").select_option("3")
    for a in solutions[3]["path"][:2]:m.locator(f'[data-act="{a}"]').tap()
    info["phone_demo"]=[m.locator("#message").inner_text(),m.evaluate("[innerWidth,document.documentElement.scrollWidth]")]
    m.reload();assert m.locator("#beat").inner_text()=="行动 02 拍"
    phone.close()
    return info
