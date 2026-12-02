"""Optional online integration check. Requires lxml and pinned public reference inputs."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from lxml import etree as XML

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ("https://raw.githubusercontent.com/dopefishh/pympi/"
            "e9eccc4ec37a142f1d0d643f74fa12d342a95c8f/test/sample_3.0.eaf")
XSD = "https://www.mpi.nl/tools/elan/EAFv3.0.xsd"


def fetch(url, expected):
    with urlopen(url, timeout=30) as response:
        data = response.read()
    actual = sha256(data).hexdigest()
    assert actual == expected, (url, actual)
    print(f"{len(data)} bytes  {actual}  {url}")
    return data


def main():
    source = fetch(UPSTREAM, "05a396cd3c80f14ed091159bb24c49c3ad7f4860eb5581b10b1d29566466375e")
    xsd = fetch(XSD, "59e76f90d5840813314b1e635480d044287b811ebd63a40e25cb4e73c6ad72bb")
    schema = XML.XMLSchema(XML.fromstring(xsd))
    raw = XML.fromstring(source)
    clips = [
        {"id":"A", "source":"sample.eaf", "in":2050, "out":4250, "at":0, "tiers":["gest_included"]},
        {"id":"B", "source":"sample.eaf", "in":2000, "out":2925, "at":2300, "tiers":["text"]},
    ]
    with TemporaryDirectory() as work:
        work = Path(work)
        (work / "sample.eaf").write_bytes(source)
        (work / "edit.json").write_text(json.dumps({"segments": clips}))
        subprocess.run([sys.executable, "-B", str(ROOT / "splice.py"), str(work / "edit.json"), str(work / "out")],
                       capture_output=True, text=True, check=True)
        out = XML.parse(str(work / "out/merged.eaf"))
        schema.assertValid(out)
        for path in [ROOT / "examples/jetty.eaf", ROOT / "examples/slipway.eaf", ROOT / "evidence/example/merged.eaf",
                     ROOT / "evidence/selection/merged.eaf"]:
            schema.assertValid(XML.parse(str(path)))
        m = json.loads((work / "out/mapping.json").read_text())
        assert [s["included_tiers"] for s in m["segments"]] == [["text","gest_included"],["text"]]
        slot_times = {s.get("TIME_SLOT_ID"): int(s.get("TIME_VALUE")) for s in raw.xpath("//TIME_SLOT[@TIME_VALUE]")}
        dst_times = {s.get("TIME_SLOT_ID"): int(s.get("TIME_VALUE")) for s in out.xpath("//TIME_SLOT")}
        nodes = {a.get("ANNOTATION_ID"): a for a in out.xpath("//TIER/ANNOTATION/*")}
        assert len(nodes) == len(m["annotations"])
        wanted = {}
        for clip in clips:
            included = {"text", *clip["tiers"]}
            for tier in raw.findall("TIER"):
                if tier.get("TIER_ID") not in included:
                    continue
                for a in tier.findall("ANNOTATION/ALIGNABLE_ANNOTATION"):
                    left = max(clip["in"], slot_times[a.get("TIME_SLOT_REF1")])
                    right = min(clip["out"], slot_times[a.get("TIME_SLOT_REF2")])
                    if left < right:
                        key = clip["id"], a.get("ANNOTATION_ID")
                        wanted[key] = [left-clip["in"]+clip["at"], right-clip["in"]+clip["at"]]
        assert {(a["segment"], a["source_id"]): a["output_ms"] for a in m["annotations"]} == wanted
        child_count = 0
        for a in m["annotations"]:
            n = nodes[a["output_id"]]
            assert [dst_times[n.get(k)] for k in ("TIME_SLOT_REF1","TIME_SLOT_REF2")] == a["output_ms"]
            if a["tier"] == "gest_included":
                child_count += 1
                parent = nodes[a["output_parent"]]
                assert parent.getparent().getparent().get("TIER_ID") == "text"
                assert dst_times[parent.get("TIME_SLOT_REF1")] <= a["output_ms"][0]
                assert dst_times[parent.get("TIME_SLOT_REF2")] >= a["output_ms"][1]
        assert child_count > 0
        assert out.xpath("//LANGUAGE[@LANG_ID='eng']") and out.xpath("//LICENSE")
        assert all(out.xpath("//EXTERNAL_REF[@EXT_REF_ID=$id]", id=n.get("EXT_REF")) for n in out.xpath("//*[@EXT_REF]"))
        assert out.xpath("//*[@EXT_REF]")
        print("source tiers:", len(raw.findall("TIER")), "source annotations:", len(raw.xpath("//TIER/ANNOTATION/*")))
        for seg in m["segments"]:
            print(seg["id"], seg["included_tiers"], seg["annotation_count"], "retained")
        print("verified", len(nodes), "projected intervals,", child_count, "child-parent links, licenses, language and external refs")
        print("Official EAF 3.0 XSD passed for the upstream projection, both bundled inputs and both bundled results.")


if __name__ == "__main__":
    main()
