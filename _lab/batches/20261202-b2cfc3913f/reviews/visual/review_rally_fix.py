"""Check imported and restored drives plus one physically distinct braking decision."""
import json

def review(browser, page, project, temp, out):
    def txt(id):return page.locator("#"+id).inner_text()
    def click(id):page.locator("#"+id).click()
    def import_run(rec):
        page.locator("#file").set_input_files({"name":"visitor.json","mimeType":"application/json","buffer":json.dumps(rec).encode()})
        page.wait_for_function("document.querySelector('#restore') && !document.querySelector('#restore').hidden")
    def export_run():
        with page.expect_download() as dl:click("export")
        file=temp/"re-export.json";dl.value.save_as(file)
        return json.loads(file.read_text())
    whole=json.loads((project/"demo/hook.json").read_text())
    local=export_run()
    assert local["actions"]==[[0,1]] and txt("pb")=="15"
    import_run(whole)
    assert txt("clock")=="00" and txt("pb")=="15"
    click("drive");click("drive");click("restart")
    assert txt("condition")=="回放 1/14"
    click("watch")
    assert txt("clock")=="01" and export_run()==local
    import_run(whole)
    page.reload()
    assert txt("clock")=="01" and txt("pb")=="15" and export_run()==local
    short={**whole,"actions":whole["actions"][:5]}
    import_run(short)
    page.once("dialog",lambda d:d.dismiss())
    click("restore")
    assert page.locator("#restore").is_visible() and txt("condition")=="回放 0/5"
    click("watch");assert export_run()==local
    import_run(short);page.once("dialog",lambda d:d.accept());click("restore")
    assert txt("clock")=="05" and txt("velocity")=="(3, -1)" and export_run()==short and txt("pb")=="15"
    page.reload()
    assert txt("clock")=="05" and txt("pb")=="15"
    measured={}
    for x in (-1,0,1):
        page.get_by_role("button",name=f"加速度 {x},0",exact=True).click();click("compare")
        measured[str(x)]=txt("message")
        assert txt("clock")=="05" and export_run()==short
    assert "最快 9 拍" in measured["-1"] and "最快 10 拍" in measured["-1"] and "失去完赛路径" in measured["1"]
    page.get_by_role("button",name="加速度 -1,0",exact=True).click();click("compare")
    page.evaluate("window.scrollTo(0,0)");page.screenshot(path=out/"brake-v-coast.png")
    phone=browser.new_context(viewport={"width":360,"height":740},has_touch=True,is_mobile=True)
    m=phone.new_page();m.goto(page.url)
    m.locator("#file").set_input_files(project/"demo/larch.json")
    m.wait_for_function("!document.querySelector('#restore').hidden")
    assert m.locator("#pb").inner_text()=="—" and "0 / 3" in m.locator("#saved").inner_text()
    for _ in range(6): m.locator("#drive").tap()
    assert m.locator("#clock").inner_text()=="06"
    m.locator("#drive").tap()
    assert m.locator("#clock").inner_text()=="00" and m.locator("#pb").inner_text()=="—"
    m.locator("#courses button").nth(2).tap()
    for x,y in short["actions"]:
        m.get_by_role("button",name=f"加速度 {x},{y}",exact=True).tap();m.locator("#drive").tap()
    m.get_by_role("button",name="加速度 -1,0",exact=True).tap();m.locator("#compare").tap()
    assert "最快 9 拍" in m.locator("#message").inner_text() and m.evaluate("innerWidth==document.documentElement.scrollWidth")
    m.evaluate("window.scrollTo(0,0)");m.screenshot(path=out/"mobile-compare.png")
    phone.close()
    return {"before_guest_local":local,"visitor_finished_without_changing_personal":True,
            "cancel_and_exit_preserved_own":True,"refresh_during_visitor_preserved_own":True,
            "explicit_restore_turn":5,"personal_after_restore":"15","restored_velocity":[3,-1],"braking_comparison":measured,
            "new_mobile_guest_pb":None,"new_mobile_guest_wins":0,"mobile_comparison_no_overflow":True}
