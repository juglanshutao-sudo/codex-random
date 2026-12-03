"""Extract the actual handoff from separately printed, reopened ledgers."""
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import fitz
from playwright.sync_api import sync_playwright

from desk import ROOT, page
from ledger import Ledger


def handoff(db, stop, loaded):
    ledger = Ledger(db, ROOT / "layout.json")
    ledger.event("open", "open", 1, 0)
    if loaded:
        ledger.event("load1", "pick", 1, 0, "SL 4102")
        ledger.event("load2", "pick", 1, 0, "CP 8027")
    if stop:
        ledger.event("next", "next", 1, 0)
    if loaded:
        ledger.event("deliver", "drop", 1, 1, "SL 4102")
    ledger.event("stop", "close", 1, stop)
    return page(Ledger(db, ROOT / "layout.json").state(), static=True)


with TemporaryDirectory() as tmp, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    tab = browser.new_page()
    checks = []
    for name, cursor, loaded in [("松岭", 0, False), ("谷仓", 1, False), ("谷仓", 1, True)]:
        tab.set_content(handoff(Path(tmp) / f"{cursor}-{loaded}.sqlite", cursor, loaded))
        with fitz.open(stream=tab.pdf(prefer_css_page_size=True), filetype="pdf") as pdf:
            text = re.sub(r"\s+", "", pdf[0].get_text())
        block = text.split("实际交班站·")[1].split("分站取送清单")[0]
        assert block.startswith(name)
        assert ("实际编组·1辆·42尺CP8027·42尺" if loaded else "实际编组·0辆·0尺空编组") in block
        checks.append(block)
    browser.close()
    print(json.dumps(checks, ensure_ascii=False, indent=2))
