"""Exercise the reviewer reproductions in Chromium, including a modified case."""
import copy
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
import build
from render import submit, audit_record


def main():
    cases = copy.deepcopy(build.CASES)
    clue = cases[0]["clues"]["ready"]
    clue.update(clock="rail",quote="收据由随车守车员按铁路怀表登记。")
    line = dict(build.LINE,cases=cases)
    record = build.solve(line,cases[0])["evidence"]["ready"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or
                ("/usr/bin/chromium" if Path("/usr/bin/chromium").exists() else None))
        p = browser.new_page()
        p.set_content((build.DEMO/"index.html").read_text())
        p.get_by_role("button",name="夜递 · 晨报纸型").click()
        audit_record(p,"night","sun",10,"09/24 06:09","09/24 06:11")
        old={}
        for key,value in [("first","N7"),("second","M25"),("arrival","09/23 06:05")]:
            output=submit(p,"night","N5","M23","09/24 06:05","稳妥")
            field=p.locator(f'#night [name="{key}"]')
            if key=="arrival":
                field.fill(value)
            else:
                field.select_option(value)
            old[key]="稳妥" in output.inner_text()
        build.LINE,build.CASES=line,cases
        custom=browser.new_page()
        custom.set_content(build.web_page())
        audit_record(custom,"day","rail",0,"09/23 11:48")
        out=submit(custom,"day","L13","R22","09/23 12:32","稳妥")
        out.locator('summary').click()
        detail=out.locator('details p').first.inner_text()
        print(json.dumps({"version":"current","stale_after_edit":old,
             "rail_ready":record,"printed_explanation":detail},ensure_ascii=False,indent=2))
        assert not any(old.values())
        assert record["offset"] == 0
        assert "经度项" not in detail
        assert record["rail"]==[clue["stamp"]]
        line["equation"]["1897-09-24"]=6
        assert "09/24 取 +6 分" in build.print_book()
        assert "09/24 取 +6 分" in build.web_page()
        browser.close()


if __name__=="__main__":
    main()
