"""Black-box checks for the vat coordinate system and 1:1 printable artifact."""
import base64
import json
import struct
import xml.etree.ElementTree as ET
import zlib


def verify_layout(work, run, require):
    folder = work / "inputs"
    source = folder / "overlap.json"
    case = folder / "placement-test.json"
    model = json.loads(source.read_text(encoding="utf-8"))

    def request(command, fmt="json", ok=True, output=None):
        args = ["leafcast.cjs", command, case, "--format", fmt]
        if command == "issue":
            args.extend(["--by", "定位复核"])
        if output:
            args.extend(["--out", output])
        return run(*args, ok=ok)

    def draft():
        case.write_text(json.dumps(model, ensure_ascii=False), encoding="utf-8")
        return json.loads(request("inspect").stdout)

    def issues(report):
        return {item["code"]: item for item in report["registration"]["issues"]}

    report = draft()
    overlap = issues(report)
    require(not report["capacity"]["over"] and report["capacity"]["used_cm2"] == 5, "under capacity")
    require(overlap["footprint_overlap"]["count"] == 8, "8 envelope pixels")
    require(overlap["loss_overlap"]["count"] == 1, "1 repeated loss pixel")
    require(overlap["loss_overlap"]["leaves"] == ["叶 12r", "叶 13r"], "pair IDs")
    require(overlap["footprint_overlap"]["bounds_px"] == [0, 0, 1, 3], "full overlap bounds")
    nonempty = work / "prior-issued.svg"
    nonempty.write_text("old report", encoding="utf-8")
    for fmt in ("svg", "sheet", "csv", "json"):
        out = work / ("conflict." + fmt)
        failure = request("issue", fmt, ok=False, output=out)
        require("footprint_overlap" in failure.stderr and "loss_overlap" in failure.stderr, fmt)
        require(not failure.stdout and not out.exists(), "no signed output " + fmt)
    request("issue", "svg", ok=False, output=nonempty)
    require(nonempty.read_text(encoding="utf-8") == "old report", "preserve existing plate")

    def plate(command):
        root = ET.fromstring(request(command, "svg").stdout)
        node = lambda name: root.find(".//{http://www.w3.org/2000/svg}" + name)
        rect = next(r for r in root.iter("{http://www.w3.org/2000/svg}rect") if r.get("id") == "vat-frame")
        require(root.get("width").endswith("mm") and root.get("height").endswith("mm"), "mm print page")
        vw = root.get("viewBox").split()
        require(float(vw[2]) == float(root.get("width")[:-2]) and float(vw[3]) == float(root.get("height")[:-2]), "1 viewBox unit is 1 mm")
        require((rect.get("width"), rect.get("height")) == ("40", "40"), "physical vat frame 40 x 40 mm")
        uri = node("image").get("{http://www.w3.org/1999/xlink}href")
        png = base64.b64decode(uri.split(",")[1], validate=True)
        require(png[:8] == b"\x89PNG\r\n\x1a\n", "embedded actual PNG")
        i, payload = 8, bytearray()
        while i < len(png):
            n = struct.unpack(">I", png[i:i+4])[0]
            kind, data = png[i+4:i+8], png[i+8:i+8+n]
            require(struct.unpack(">I", png[i+8+n:i+12+n])[0] == zlib.crc32(kind + data), "PNG CRC")
            if kind == b"IDAT":
                payload.extend(data)
            if kind == b"IHDR":
                require(struct.unpack(">II", data[:8]) == (4, 4), "source resolution")
            i += n + 12
        raster = zlib.decompress(payload)
        return [v for row in range(4) for v in raster[row*5+1:row*5+5]]

    require(plate("inspect").count(8) == 1, "printed repeated loss")
    model["leaves"][1]["placement"]["dx_px"] = 1
    only_shape = issues(draft())
    require(set(only_shape) == {"footprint_overlap"}, "disjoint holes still touch paper")
    require(only_shape["footprint_overlap"]["first_px"] == [1, 0], "translated location")
    require(only_shape["footprint_overlap"]["count"] == 4, "translated shape")
    model["leaves"][1]["placement"]["dx_px"] = 3
    require(issues(draft())["outside_vat"]["first_px"] == [4, 0], "outside location")
    model["leaves"][1]["placement"]["dx_px"] = 2
    require(draft()["registration"]["ok"], "repaired placement")
    signed = json.loads(request("issue").stdout)
    require(signed["status"] == "issued" and signed["total"]["stock_ml"] == 20, "repaired signed dose")
    image = plate("issue")
    require(image.count(6) == 5 and not any(x in (7, 8) for x in image), "repaired physical plate")
    model["leaves"][0].pop("placement")
    require("missing_footprint" in issues(draft()), "legacy draft readable")
    require("missing_footprint" in request("issue", ok=False).stderr, "require leaf envelope before mixing")
    model = json.loads(source.read_text(encoding="utf-8"))
    third = dict(model["leaves"][1], id="叶 14r")
    model["leaves"].append(third)
    all_pairs = [p for p in draft()["registration"]["issues"] if p["code"] == "footprint_overlap"]
    require(len(all_pairs) == 3, "all three pairs")
    model["leaves"] = model["leaves"][:1]
    model["leaves"][0]["placement"]["footprint"] = "masks/sliver.pbm"
    (folder / "masks/sliver.pbm").write_text("P1\n6 6\n"+"0"*7+"1"+"0"*28, encoding="utf-8")
    require("loss_outside_footprint" in issues(draft()), "own loss outside envelope")
    print("LAYOUT PASS | 5/16 cm² yet 8 paper + 1 loss overlap | dx=1 paper-only | dx=2 signed 20 mL | 40 x 40 mm plate")
