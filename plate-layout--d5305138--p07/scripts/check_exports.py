"""Check bundle hashes, XML parseability and actual Unicode PDF extraction."""
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
results=[]
for case in ["96","384","custom","empty","unicode"]:
    folder=ROOT/f"examples/output-{case}"
    manifest=json.loads((folder/"exports.json").read_text())
    checks=[]; svg_count=0
    for item in manifest["files"]:
        path=folder/item["name"]
        actual=hashlib.sha256(path.read_bytes()).hexdigest()
        if actual!=item["sha256"]: raise RuntimeError(f"Hash mismatch: {path}")
        checks.append({"file":item["name"],"sha256":actual,"matches":True})
        if path.suffix==".svg":
            if ET.parse(path).getroot().tag!="{http://www.w3.org/2000/svg}svg": raise RuntimeError("Invalid SVG root")
            svg_count+=1
    results.append({"case":case,"plan_sha256":manifest["plan_sha256"],"files_checked":len(checks),"svg_parsed":svg_count,"files":checks})
    print(f"{case}: {len(checks)} artifact hashes; {svg_count} SVGs parsed")
(ROOT/"evidence/export-integrity.json").write_text(json.dumps(results,indent=2)+"\n")
text=subprocess.check_output(["pdftotext","-layout",str(ROOT/"examples/output-unicode/plate-atlas.pdf"),"-"],text=True)
phrases=["孔板排布复核","样本甲","样本乙","共享显示名称","载体","处理","生物一","缓冲液空白"]
checks={phrase:phrase in text for phrase in phrases}
if not all(checks.values()): raise RuntimeError(f"Missing PDF text: {checks}")
(ROOT/"evidence/unicode-extracted.txt").write_text(text,encoding="utf-8")
(ROOT/"evidence/unicode-text-check.json").write_text(json.dumps({"checks":checks,"all_found":True,"scope":"pdftotext extraction only; actual images are separately inspected","visual_review_record":"docs/visual-review.md"},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Unicode PDF: all eight expected phrases extracted. Visual legibility requires separate image inspection.")
