"""Run from V3 root. Test independent counterfactual gate and key interactions."""
import tempfile,json,shutil,subprocess,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
def cli(*a,rc=0):
    r=subprocess.run([sys.executable,"-B","score.py",*a],capture_output=True,text=True)
    assert r.returncode==rc,(a,r)
    return r.stdout.strip() or r.stderr.strip()
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);f=d/"levels.json";tape=d/"won.json"
    levels=json.loads(Path("levels.json").read_text());f.write_text(json.dumps(levels))
    before=f.read_bytes()
    print(cli("embers","EEEB","--levels",f,"--save",f,rc=2));assert f.read_bytes()==before
    print("enabled",cli("embers","EEED","--levels",f).splitlines()[-2:])
    print("enabled",cli("embers","EEEB","--levels",f,"--save",tape).splitlines()[-2:])
    assert "won" in cli("--load",tape,"--levels",f)
    levels[-1]["burn_gate"]=False;f.write_text(json.dumps(levels))
    assert all("won" in cli("embers",word,"--levels",f) for word in ("EEEB","EEED"))
    print("gate disabled: both paths won. Old tape under edited gate:",cli("--load",tape,"--levels",f,rc=2))
proc=subprocess.Popen([sys.executable,"-B","serve.py","--port","0"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
try:
    url=proc.stdout.readline().strip().split()[-1]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        page=b.new_page(viewport={"width":390,"height":844})
        page.goto(url);page.locator("#level").select_option("embers");expect(page.locator("#title")).to_have_text("余烬双门")
        station=page.locator("#coins").get_by_role("button",name="投 E，");station.focus()
        for i in range(1,4):
            page.keyboard.press("Enter");expect(page.locator("#beat")).to_contain_text(f"已演 {i}")
            print("E, beat",i,"focus",page.evaluate("document.activeElement.ariaLabel"))
        page.locator("#hint").click();expect(page.locator("#notice")).to_contain_text("可尝试 B")
        page.locator("#coins").get_by_role("button",name="投 D，").click();expect(page.locator("#result")).to_contain_text("失手")
        page.locator("#undo").click();expect(page.locator("#beat")).to_contain_text("已演 3")
        page.locator("#map").get_by_role("button",name="向 B 投币").click();expect(page.locator("#result")).to_contain_text("通关")
        page.locator("#tapes summary").click();page.locator("#replay").click()
        for i in range(4):page.locator("#nextFrame").click()
        print("undo D / deposit B / final replay:",page.locator("#frame").inner_text());print("browser",b.version)
        b.close()
finally:
    proc.terminate();proc.wait()
