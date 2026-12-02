"""Run the public CLI; recover both poems independently from positioned outlines."""
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
NS = "{http://www.w3.org/2000/svg}"
LINK = "{http://www.w3.org/1999/xlink}href"

def run(out, *args, error=None):
    call = subprocess.run([sys.executable, str(ROOT/"orbit.py"), "--out", str(out), *args],
                          text=True, capture_output=True)
    if error is None:
        assert call.returncode == 0, call.stderr
    else:
        assert call.returncode == 2 and error in call.stderr, call.stderr
    return call

def read_plate(path):
    tree = ET.parse(path)
    page = tree.getroot()
    assert (page.get("width"), page.get("height")) == ("210mm","297mm")
    work = json.loads(page.find(f"{NS}metadata[@id='edition']").text)
    outlines = {p.get("id"): p.get("d") for p in page.findall(f"{NS}defs/{NS}path")}
    glyphs = []
    for node in page.findall(f"{NS}g[@id='poem-ring']/{NS}g/{NS}use"):
        ref = node.get(LINK)[1:]
        assert outlines[ref] and ref.startswith("c")
        char = chr(int(ref[1:]))
        x, y, scale, neg = map(float, re.findall(r"-?\d+\.?\d*",node.get("transform")))
        assert scale == -neg
        size = scale*1000
        x += size/2
        y -= size*0.37
        angle = math.atan2(x-420,569-y)
        glyphs.append((round(angle,6)%(2*math.pi),char))
    ring = "".join(c for _,c in sorted(glyphs))
    n = len(ring)
    assert n == work["length"]*2 and ring[0] == work["anchor"]
    def read(direction):
        return ["".join(ring[(direction*(i+k))%n] for k in range(3)) for i in range(0,n,2)]
    cw, ccw = read(1), read(-1)
    assert ring == work["ring"] and cw == work["forward"] and ccw == work["return"]
    assert len(set(ring[::2])) == len(set(ring[1::2])) == n//2
    assert set(work["required"]) <= set(ring)
    phrases = work["vocabulary"]["phrases"]
    assert all(p in phrases or p[::-1] in phrases for p in cw+ccw)
    # The printed transcription under the rail must use the same glyphs.
    blocks = []
    for group in page.findall(f"{NS}g"):
        if group.get("aria-label") and len(group.get("aria-label"))==3:
            letters = "".join(chr(int(u.get(LINK)[2:])) for u in group.findall(f"{NS}use"))
            if letters in cw+ccw:
                blocks.append(letters)
    assert blocks == cw + ccw
    return work

def main():
    canonical = ROOT/"evidence/v3/borrowed-shore.svg"
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        a, b = tmp/"a.svg", tmp/"b.svg"
        run(a)
        run(b)
        assert a.read_bytes() == b.read_bytes() == canonical.read_bytes()
        legacy = ROOT / "evidence/v1/borrowed-shore.svg"
        run(b, "--reprint", str(legacy))
        assert a.read_bytes() == b.read_bytes()
        def plate(path):
            page = ET.parse(path)
            return next(g.get("aria-label") for g in page.iter() if "PLATE " in g.get("aria-label",""))
        run(b,"--seed","14","--anchor","月","--length","6","--require","灯")
        assert plate(a).split(" / ")[0] == plate(b).split(" / ")[0] and plate(a) != plate(b)
        w = read_plate(a)
        print("默认版三份逐字节相同", hashlib.sha256(a.read_bytes()).hexdigest())
        print("按实际 SVG 字形坐标顺读", " / ".join(w["forward"]))
        print("按实际 SVG 字形坐标逆读", " / ".join(w["return"]))
        run(b,"--seed","15")
        assert read_plate(b)["ring"] != w["ring"]
        run(b,"--anchor","窗","--length","5","--require","舟月")
        print("五句约束版", " / ".join(read_plate(b)["forward"]))
        for length in range(3,9):
            run(b,"--length",str(length))
            read_plate(b)
        source = tmp/"custom.json"
        editable = {"title":"泊月", "phrases":["潮泊月","月载舟","舟衔潮"]}
        source.write_text(json.dumps(editable,ensure_ascii=False))
        run(b,"--vocab",str(source),"--length","3")
        assert read_plate(b)["title"] == "泊月"
        before = b.read_bytes()
        for args,message in [
            (["--length","3","--anchor","窗","--require","岸月潮"], "无闭环"),
            (["--anchor","雪"], "未出现在任何句端"),
            (["--require","雪"], "缺少必含字"),
            (["--length","9"], "环长范围"),
            (["--seed","-1"], "种子范围")]:
            run(b,*args,error=message)
        editable["phrases"][0]="月载舟"
        source.write_text(json.dumps(editable))
        run(b,"--vocab",str(source),error="已经收录")
        source.write_text('{"title":')
        run(b,"--vocab",str(source),error="无法排印")
        assert b.read_bytes() == before
        print("三至八句、改词和换种通过；七个错误输入均保留前一张版。")
        probe = subprocess.check_output([sys.executable, str(ROOT/"evidence/v0/probe.py")])
        assert probe == (ROOT/"evidence/v0/output.txt").read_bytes()
        print("V0 闭合和断链实验记录一致。")

if __name__ == "__main__":
    main()
