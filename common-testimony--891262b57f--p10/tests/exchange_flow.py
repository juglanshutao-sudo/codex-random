"""Public two-device workflow. Each author runs in an isolated browser context."""
import json


def upload(page, opener, path):
    with page.expect_file_chooser() as chooser:
        page.locator(opener).click()
    chooser.value.set_files(str(path))


def wait_message(page, element, text):
    page.wait_for_function("([id,msg])=>document.getElementById(id).textContent.includes(msg)",
                           arg=[element,text])


def check_exchange(browser,url,out,save_download,check_pdf,errors):
    ctx_a=browser.new_context(viewport={"width":1152,"height":860},locale="zh-CN")
    ctx_b=browser.new_context(viewport={"width":360,"height":812},has_touch=True,is_mobile=True,locale="zh-CN")
    a,b=ctx_a.new_page(),ctx_b.new_page()
    for page in [a,b]:
        page.on("pageerror", lambda e:errors.append(str(e)))
        page.goto(url)
    a.locator("#edit").click()
    a.locator("#drafttitle").fill("渡灯")
    a.locator("#roleA").fill("松缆的人");a.locator("#roleB").fill("守岸的人")
    a.locator("#source").fill("退潮时 我 留在 岸上 。\n我 放走 了 船 。\n我 没有 放走 船 。")
    a.locator("#form .primary").click()
    for i in [9,0,8,1,7,2,6,3,4,5]:
        a.locator(f"#word-{i}").click()
    a.locator("#exchange summary").click()
    master=out/"exchange-mother.json"
    save_download(a,"下载空白母文",master)
    assert json.loads(master.read_text())["marks"]==[[],[]]
    packet_a=out/"exchange-a.json"
    save_download(a,"导出甲稿",packet_a)
    upload(b,"#load",master)
    wait_message(b,"message","重开作品");b.locator("#vb").click()
    assert b.locator(".word[aria-pressed=true]").count()==0
    for i in [14,13,12,11,10,4,3,2,1,0]:
        b.locator(f"#word-{i}").tap()
    b.locator("#exchange summary").tap()
    packet_b=out/"exchange-b.json"
    save_download(b,"导出乙稿",packet_b)
    A=list(range(10));B=list(range(5))+list(range(10,15))
    assert json.loads(packet_a.read_text())["positions"]==A
    b_packet=json.loads(packet_b.read_text())
    assert b_packet["positions"]==B
    assert set(b_packet)=={"format","mother","side","positions"} and set(b_packet["mother"])=={"title","roles","lines"}

    # Wrong receiver and alternative tokenization both produce a visible rejection.
    upload(a,"#receiverole",packet_a);wait_message(a,"exchangeinfo","当前角色")
    from copy import deepcopy
    mismatched=deepcopy(b_packet)
    mismatched["mother"]["lines"][0]=["退","潮时我","留在","岸上","。"]
    bad=out/"exchange-rejected.json"
    bad.write_text(json.dumps(mismatched,ensure_ascii=False,indent=2)+"\n")
    upload(a,"#receiverole",bad);wait_message(a,"exchangeinfo","母文词格或分行不同")
    assert a.locator(".word[aria-pressed=true]").count()==10
    assert not a.locator("#mergebox").is_visible()
    # A has an earlier local reading for B. Compare it and cancel once, then accept.
    a.locator("#vb").click();a.locator("#word-7").click();a.locator("#va").click()
    upload(a,"#receiverole",packet_b);a.locator("#mergebox").wait_for()
    assert a.locator("#beforeids").inner_text()=="词位 8"
    assert a.locator("#afterids").inner_text()=="词位 1、2、3、4、5、11、12、13、14、15"
    a.screenshot(path=out/"merge-preview.png")
    a.locator("#dismissmerge").click()
    a.locator("#vb").click()
    assert a.locator(".word[aria-pressed=true]").count()==1
    a.locator("#va").click()
    upload(a,"#receiverole",packet_b);a.locator("#applymerge").click()
    a.locator("#vc").click()
    texts=a.locator("#readings .excerpt p").all_inner_texts()
    assert texts==["退潮时我留在岸上。","退潮时我留在岸上。我放走了船。","退潮时我留在岸上。我没有放走船。"]
    a.locator("#undo").click()
    assert a.locator("#readings .excerpt p").first.inner_text()=="了"
    a.locator("#redo").click()
    assert a.locator("#readings .excerpt p").all_inner_texts()==texts
    a.locator("#va").click()
    upload(a,"#receiverole",packet_b);wait_message(a,"exchangeinfo","已与本机一致")
    assert not a.locator("#mergebox").is_visible()
    # B independently receives A and exports an identical completed work.
    upload(b,"#receiverole",packet_a);b.locator("#applymerge").tap()
    merged=out/"exchange-merged.json"
    save_download(b,"保存作品",merged)
    merged_doc=json.loads(merged.read_text())
    assert merged_doc["marks"]==[A,B]
    b.reload();b.locator("#vc").tap()
    assert b.locator("#readings .excerpt p").all_inner_texts()==texts
    a.locator("#vc").click()
    a_doc=out/"exchange-a-work.json"
    save_download(a,"保存作品",a_doc)
    assert json.loads(a_doc.read_text())==merged_doc
    a_doc.unlink()  # identical duplicate evidence
    a.pdf(path=out/"exchange-plates.pdf",prefer_css_page_size=True,print_background=True)
    merged_print=check_pdf(out/"exchange-plates.pdf",merged_doc)
    assert merged_print["raster_overlap"]==[0,1,2,3,4]
    save_download(a,"导出对读文本",out/"exchange-readings.txt")
    assert "共同底稿\n退潮时我留在岸上。\n词位 1、2、3、4、5" in (out/"exchange-readings.txt").read_text()
    # A later submission may deliberately empty a role. Show the loss before
    # committing; undo restores the entire previous work including both voices.
    b.locator("#vb").click();b.locator("#clear").tap();b.locator("#exchange summary").tap()
    empty=out/"exchange-empty-test.json";save_download(b,"导出乙稿",empty)
    a.locator("#va").click();upload(a,"#receiverole",empty);a.locator("#mergebox").wait_for()
    assert a.locator("#afterwords").inner_text()=="〔空〕"
    a.locator("#applymerge").click();a.locator("#vc").click()
    assert a.locator("#readings .excerpt p").first.inner_text()=="还没有共同保留的词。"
    a.locator("#undo").click()
    assert a.locator("#readings .excerpt p").all_inner_texts()==texts
    empty.unlink()
    ctx_a.close();ctx_b.close()
    return {"isolated_browser_contexts":2,"merged_on_both_devices":True,"readings":texts,
            "verified":["single-side files","wrong side rejected","same visible text retokenized rejected",
                         "conflict preview/cancel/apply","undo/redo","duplicate delivery","reload","empty incoming role/undo"],
            "print":merged_print}
