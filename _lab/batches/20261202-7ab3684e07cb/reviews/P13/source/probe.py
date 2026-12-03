"""Independent CLI replay for pixel-source repairs. Argument: frozen project folder."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

root = Path(sys.argv[1]).resolve()
def cli(*args, expected=0):
    result = subprocess.run([sys.executable, "-B", str(root / "retrace.py"), *map(str,args)], text=True, capture_output=True)
    assert result.returncode == expected, (args, result)
    return result.stdout

with TemporaryDirectory() as tmp:
    temp = Path(tmp)
    source = temp / "three.loom"
    source.write_text("""canvas 6 1 n
ink n #000000
ink a #ff0000
ink b #00ff00
ink c #0000ff
tile snake
aa
end
draw ribbons snake 0 0 3 2 0 x
""")
    assert cli("render", source).strip() == "aaaaaa"
    tr = json.loads(cli("trace", source, "2,0"))
    assert tr["same_visible_literal"] == [[0,0],[2,0],[4,0]]
    print("visible_instances",tr["same_visible_literal"])
    constrained = ["--want","2,0=b","--pin","0,0","--pin","4,0"]
    rep = json.loads(cli("solve", source, *constrained, "--json"))
    assert {c["id"] for c in rep["candidates"]} == {"shade/b","fork/b"}
    print("candidate_id,source_lines,collateral",[(c["id"],c["source_lines"],c["collateral"]) for c in rep["candidates"]])
    for c in rep["candidates"]:
        saved = temp / (c["id"].split("/")[0]+".loom")
        cli("solve",source,*constrained,"--pick",c["id"],"--write",saved)
        svg = saved.with_suffix(".svg")
        cells = cli("render",saved,"--svg",svg).strip()
        assert cells == c["after"][0] and len(ET.parse(svg).getroot()) == 6
        original = saved.read_bytes()
        cli("solve",source,*constrained,"--pick",c["id"],"--write",saved,expected=2)
        assert saved.read_bytes() == original
        print("reopened", c["id"], cells)
    both = ["--want","0,0=b","--want","4,0=c","--pin","2,0"]
    report = json.loads(cli("solve",source,*both,"--json"))
    print("two-goal candidate count",len(report["candidates"]))
    one=temp/"one.loom"
    two=temp/"two.loom"
    cli("solve",source,"--want","0,0=b","--pick","fork/b","--write",one)
    cli("solve",one,"--want","4,0=c","--pin","0,0","--pin","2,0","--pick","fork/c","--write",two)
    assert cli("render",two).strip()=="baaaca"
    print("manual_two_edit_witness",cli("render",two).strip())
