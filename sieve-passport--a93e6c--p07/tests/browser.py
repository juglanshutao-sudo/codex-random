"""Exercise the local workbench and reopen the downloaded report. Serve only the project directory on loopback."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.getenv("SIEVE_EVIDENCE_DIR", ROOT / "evidence" / "v3"))
OUT.mkdir(exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT)) as http, sync_playwright() as pw, TemporaryDirectory() as tmp:
    Thread(target=http.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1365,"height":920}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{http.server_port}/index.html")
    page.wait_for_selector("#plot svg")
    
    assert len(page.locator(".passing").all()) == 7
    assert page.locator(".passing").nth(3).inner_text() == "60.13"
    print("Reference: 7 sieve rows rendered; D50 =",page.locator("button.chosen span").inner_text(),"mm")
    page.get_by_label("载入参考样表").select_option("2")
    assert "1–2" == page.locator("button.chosen span").inner_text()
    page.get_by_role("button",name="D10 < 0.5 mm").click()
    assert "小于最小筛孔" in page.locator("#trace").inner_text()
    page.get_by_label("查询分位").fill("35")
    assert page.locator(".chosen span").inner_text() == "0.7071"
    page.get_by_label("底盘净质量 g").fill("21")
    assert "超差" in page.locator("#audit b").inner_text()
    assert page.locator(".chosen span").inner_text() == "暂缓"
    page.get_by_label("底盘净质量 g").fill("20")
    page.get_by_role("button",name="添加筛层").click()
    assert page.locator("#save").is_disabled() and not page.locator("#plot svg").count()
    page.get_by_label("第 5 层孔径 mm").fill("0.25")
    page.get_by_label("第 5 层留存 g").fill("0")
    assert page.locator("#save").is_enabled()
    page.get_by_role("button",name="删除第 5 层").click()
    page.locator("#name").fill("核查 sample")
    with page.expect_download() as dl:
        page.get_by_role("button",name="导出报告").click()
    path = Path(tmp) / "download.sieve.json"
    dl.value.save_as(path)
    saved = json.loads(path.read_text())
    assert saved["input"]["name"] == "核查 sample" and saved["result"]["status"] == "within_tolerance"
    assert abs(next(q["mm"] for q in saved["result"]["percentiles"] if q["percent"]==35) - 0.5**0.5) < 1e-10
    page.reload()
    page.locator("#file").set_input_files(path)
    page.wait_for_selector("#notice:has-text('已导入')")
    assert page.locator("#name").input_value() == "核查 sample" and page.locator(".chosen span").inner_text() == "0.7071"
    print("Plateau and censoring, QA withholding, add/delete, invalidation, JSON download and reload: verified")
    # UI regressions from V1 independent review.
    base = json.loads(path.read_text())
    base["input"]["lab_note"] = "N" * 148900
    original = json.dumps(base,ensure_ascii=False).encode()
    before_path = Path(tmp) / "old-large.sieve.json"
    before_path.write_bytes(original)
    page.locator("#file").set_input_files(before_path)
    page.wait_for_selector("#notice:has-text('已导入')")
    page.get_by_label("底盘净质量 g").fill("0"*151000+"20")
    query = page.get_by_label("查询分位")
    for draft in ["", "100", "bad"]:
        query.fill(draft)
        assert query.get_attribute("aria-invalid") == "true"
        assert page.locator(".passing").first.inner_text() == "80.00"
        assert page.locator("#save").is_enabled() and page.locator("#plot svg").is_visible()
        assert "D35" in page.locator("#queryHint").inner_text()
    with page.expect_download() as dl:
        page.locator("#save").click()
    corrected = Path(tmp) / "corrected.sieve.json"
    dl.value.save_as(corrected)
    canonical=json.loads(corrected.read_bytes())
    assert canonical["input"]["lab_note"] == base["input"]["lab_note"]
    assert canonical["input"]["target_pct"] == 35 and canonical["input"]["pan_g"] == 20
    page.reload()
    page.locator("#file").set_input_files(corrected)
    page.wait_for_selector("#notice:has-text('已导入')")
    assert before_path.read_bytes() == original and query.input_value() == "35"
    print(f"Legacy {len(original)} bytes, 151000 leading zeros, invalid drafts: retained balance and D35; reopened {corrected.stat().st_size} bytes, metadata preserved")
    # Failed imports preserve the sample, including when a large file and a valid
    # JSON carrying unsupported metadata are delivered in sequence.
    for blob, expected in [(b" "*(2097152+1),"2 MiB"),
        (json.dumps({"format":"sieve-passport/1","input":{**base["input"],"lab_note":"z"*1048576}}).encode(),"1 MiB")]:
        page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":blob})
        page.wait_for_selector("#notice:has-text('导入失败')")
        assert expected in page.locator("#notice").inner_text()
        assert page.locator("#name").input_value() == "核查 sample"
    page.get_by_label("载入参考样表").select_option("0")
    page.locator("details.tare summary").click()
    page.locator("#vessel").select_option("3")
    page.get_by_label("空容器").fill("433.123456")
    page.get_by_label("容器加样").fill("432")
    assert page.locator("#applyTare").is_disabled()
    page.get_by_label("容器加样").fill("561.123456")
    page.locator("#applyTare").click()
    assert page.get_by_label("第 4 层留存 g").input_value() == "128"
    page.locator("#vessel").select_option("pan")
    page.get_by_label("空容器").fill("301.111111")
    page.get_by_label("容器加样").fill("325.111111")
    page.locator("#applyTare").click()
    page.locator("#vessel").select_option("3")
    page.locator("#name").fill("CIVL 1101 · 去皮演练")
    with page.expect_download() as dl:
        page.locator("#save").click()
    weighed = Path(tmp)/"weighed.sieve.json"
    dl.value.save_as(weighed)
    (OUT / "weighed.sieve.json").write_bytes(weighed.read_bytes())
    packet=json.loads(weighed.read_bytes())
    assert packet["input"]["sieves"][3]["weighing"]["tare_g"]==433.123456
    assert packet["input"]["pan_weighing"]["gross_g"]==325.111111
    page.reload()
    page.locator("#file").set_input_files(weighed)
    page.wait_for_selector("#notice:has-text('已导入')")
    page.locator("details.tare summary").click()
    page.locator("#vessel").select_option("3")
    assert page.get_by_label("容器加样").input_value()=="561.123456"
    page.screenshot(path=OUT / "desktop.png", full_page=True)
    # Mobile: real row -> review -> exact bracket row -> back to review.
    page.set_viewport_size({"width":390,"height":844})
    row = page.get_by_label("第 4 层留存 g")
    row.fill("127")
    assert page.get_by_label("空容器").input_value()==""
    row.fill("128")
    page.locator("#tabReview").click()
    assert page.locator(".quant").is_visible() and not page.locator(".sheet").is_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=OUT / "mobile-review.png", full_page=True)
    page.get_by_role("button",name="回看 0.425 mm").click()
    assert row.evaluate("el=>el===document.activeElement")
    page.locator("#tabReview").click()
    page.locator("#tabWeigh").click()
    assert row.evaluate("el=>el===document.activeElement")
    page.screenshot(path=OUT / "mobile-weigh.png", full_page=True)
    # Replacing an edited sheet has to be deliberate. Cancel preserves data.
    page.once("dialog",lambda dlg:dlg.dismiss())
    page.get_by_label("载入参考样表").select_option("new")
    assert page.locator("#name").input_value().startswith("CIVL")
    page.once("dialog",lambda dlg:dlg.accept())
    page.get_by_label("载入参考样表").select_option("new")
    assert page.locator("#name").input_value()=="" and row.input_value()==""
    assert page.get_by_label("第 4 层孔径 mm").input_value()=="0.425"
    assert page.locator("#save").is_disabled()
    page.get_by_label("载入参考样表").select_option("1")
    page.locator("#tabReview").click()
    assert page.locator(".chosen span").inner_text() == "< 0.075"
    stress={**base["input"], "name":"跨版本上限负载", "initial_g":128000,"pan_g":0, "target_pct":33.333333,
        "lab_note":"粒"*349500, "sieves":[{"mm":129-i,"retained_g":1000,
            "weighing":{"tare_g":987654.123456,"gross_g":988654.123456}} for i in range(128)]}
    stress_path=Path(tmp)/"large128.sieve.json"
    stress_path.write_text(json.dumps({"format":"sieve-passport/1","input":stress},ensure_ascii=False))
    page.locator("#file").set_input_files(stress_path)
    page.wait_for_selector("#notice:has-text('已导入')")
    assert page.locator("#rows tr").count()==128
    page.locator("#name").fill("岩"*160)
    with page.expect_download() as dl:
        page.locator("#save").click()
    out=Path(tmp)/"roundtrip128.sieve.json"
    dl.value.save_as(out)
    page.reload()
    page.locator("#file").set_input_files(out)
    page.wait_for_selector("#notice:has-text('已导入')")
    assert page.locator("#rows tr").count()==128
    assert json.loads(out.read_bytes())["input"]["lab_note"] == stress["lab_note"]
    assert page.locator("#name").input_value()=="岩"*160
    print(f"128 sieves + tare/gross pairs + 349500 UTF-8 metadata characters: reopened {out.stat().st_size} bytes")
    # Top-level extensions belong to this imported file, separate from input/result.
    envelope = {"format":"sieve-passport/1", "input":{**base["input"],"name":"V3.1 顶层记录","lab_note":"内层备注"},
        "result":{"status":"old false result"}, "lab_record_id":"LAB-712",
        "routing":{"labels":["东区",4]}, "__proto__":{"marker":"opaque"}, "constructor":{"batch":"X"}}
    source = Path(tmp)/"envelope.sieve.json"
    source.write_text(json.dumps(envelope,ensure_ascii=False))
    before = source.read_bytes()
    page.locator("#file").set_input_files(source)
    page.wait_for_function("document.getElementById('name').value === 'V3.1 顶层记录'")
    page.get_by_label("底盘净质量 g").fill("22")
    with page.expect_download() as dl:
        page.locator("#save").click()
    rewritten = Path(tmp)/"envelope-checked.sieve.json"
    dl.value.save_as(rewritten)
    document = json.loads(rewritten.read_bytes())
    for key in ("lab_record_id","routing","__proto__","constructor"):
        assert document[key]==envelope[key],key
    assert document["input"]["pan_g"]==22 and document["result"]["status"]=="review_required"
    assert source.read_bytes()==before and not page.evaluate("Object.hasOwn(Object.prototype,'marker')")
    page.reload()
    page.locator("#file").set_input_files(rewritten)
    page.wait_for_selector("#notice:has-text('已导入')")
    too_large={**envelope,"lab_note":"A"*550000,"input":{**envelope["input"],"note":"B"*550000}}
    page.locator("#file").set_input_files({"name":"over.json","mimeType":"application/json",
        "buffer":json.dumps(too_large).encode()})
    page.wait_for_selector("#notice:has-text('1 MiB')")
    assert page.get_by_label("底盘净质量 g").input_value()=="22"
    with page.expect_download() as dl:
        page.locator("#save").click()
    unchanged=Path(tmp)/"unchanged.sieve.json"
    dl.value.save_as(unchanged)
    assert json.loads(unchanged.read_bytes())==document
    page.get_by_label("载入参考样表").select_option("0")
    with page.expect_download() as dl:
        page.locator("#save").click()
    fresh=Path(tmp)/"fresh.sieve.json"
    dl.value.save_as(fresh)
    assert set(json.loads(fresh.read_bytes()))=={"format","input","result"}
    print("V3.1: LAB-712, nested routing, __proto__ and constructor survived download/reopen; stale result recomputed; 1 MiB combined limit protected active sheet; no metadata carried into new sample")
    long_id="9223372036854775806"
    quoted={**envelope,"tracking":long_id,"input":{**envelope["input"],"name":"V3.2 引号编号"}}
    packet=json.dumps(quoted,ensure_ascii=False)
    # Create numeric literals in raw JSON so Python cannot pre-round them.
    bad_integer=packet.replace('"tracking": "'+long_id+'"','"tracking": '+long_id)
    overflow=packet.replace('"tracking": "'+long_id+'"','"tracking": {"inner": [1e400]}')
    for raw,reason in [(bad_integer,"安全整数"),(overflow,"非有限数")]:
        page.locator("#file").set_input_files({"name":"numeric.json","mimeType":"application/json","buffer":raw.encode()})
        page.wait_for_selector("#notice:has-text('"+reason+"')")
        assert "长编号请用双引号" in page.locator("#notice").inner_text()
        assert page.locator("#name").input_value()==json.loads(fresh.read_bytes())["input"]["name"]
    with page.expect_download() as dl:
        page.locator("#save").click()
    preserved=Path(tmp)/"prior.sieve.json"
    dl.value.save_as(preserved)
    assert preserved.read_bytes()==fresh.read_bytes()
    page.locator("#file").set_input_files({"name":"quoted.json","mimeType":"application/json","buffer":packet.encode()})
    page.wait_for_function("document.getElementById('name').value === 'V3.2 引号编号'")
    with page.expect_download() as dl:
        page.locator("#save").click()
    accepted=Path(tmp)/"quoted.sieve.json"
    dl.value.save_as(accepted)
    page.reload()
    page.locator("#file").set_input_files(accepted)
    page.wait_for_function("document.getElementById('name').value === 'V3.2 引号编号'")
    with page.expect_download() as dl:
        page.locator("#save").click()
    twice=Path(tmp)/"quoted-twice.sieve.json"
    dl.value.save_as(twice)
    assert json.loads(twice.read_bytes())["tracking"]==long_id
    assert accepted.read_bytes()==twice.read_bytes()
    print("V3.2: unquoted 9223372036854775806 and nested 1e400 rejected with distinct errors; original report remained byte-identical; quoted 19-digit ID survived two exports")
    assert not errors, errors
    print("V3: gross/tare sieve and pan round trip; manual change clears evidence; bracket jump returns exact focused row; protected new sheet; 390px has no overflow or page exceptions")
    browser.close()
