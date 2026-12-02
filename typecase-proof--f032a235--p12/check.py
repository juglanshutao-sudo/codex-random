"""Exercise the public CLI, compare lengths to a second API, and measure ink on PDF raster."""
from pathlib import Path
import csv
import hashlib
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

import fitz
from PIL import Image, ImageChops, ImageFont, features

ROOT = Path(__file__).resolve().parent
FONT = ROOT / "assets/DejaVuSerif.ttf"
EXAMPLE = ROOT / "example"
SAVED = EXAMPLE / "plates"


def command(*args, ok=True):
    result = subprocess.run([sys.executable, str(ROOT / "typecase.py"), *map(str, args)],
                            capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert result.returncode == (0 if ok else 2), (args, result.stdout, result.stderr)
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_paper(pdf, report):
    samples = report["samples"]
    reference_font = ImageFont.truetype(str(FONT), 512, layout_engine=ImageFont.Layout.RAQM)
    assert features.check_feature("raqm")
    dpi_scale = 2
    largest_width_error = 0
    largest_ink_error = 0
    with fitz.open(pdf) as doc:
        assert len(doc) == 3
        for page in doc:
            assert abs(page.rect.width - 210 / 25.4 * 72) < .01
            assert abs(page.rect.height - 297 / 25.4 * 72) < .01
            assert "25 mm at 100%" in page.get_text()
            assert all(v in page.get_text() for v in ("ON solid", "OFF outline", "Defaults"))
            # Independently locate ruler segments among the actual PDF drawing commands.
            horizontal = [q for drawing in page.get_drawings() for q in drawing["items"]
                          if q[0] == "l" and q[1].y == q[2].y and abs(q[1].y - (page.rect.height - 65)) < .01]
            assert any(abs((p2.x-p1.x) * 25.4 / 72 - 25) < .01 for _, p1, p2 in horizontal)
        for item in samples:
            layout = item["layout"]
            page = doc[layout["page"] - 1]
            pix = page.get_pixmap(matrix=fitz.Matrix(dpi_scale, dpi_scale), colorspace=fitz.csGRAY)
            mask = Image.frombytes("L", (pix.width, pix.height), pix.samples).point(lambda v: 255 if v < 125 else 0)
            bands = []
            for i, state in enumerate(("off", "on")):
                run = item[state]
                pillow_len = reference_font.getlength(item["text"], direction="ltr", language="en",
                                                      features=["-kern" if not i else "kern"])
                expected_len = run["advance"][0] * 512 / report["upem"]
                error = abs(pillow_len - expected_len)
                largest_width_error = max(largest_width_error, error)
                assert error < .1, (item["text"], state, pillow_len, expected_len)
                x, y = layout["x_pt"], layout["baselines_pt"][i]
                scale = layout["scale_pt_per_unit"]
                y_top = (page.rect.height - y) * dpi_scale
                area = (220, round(y_top - 106), 1112, round(y_top + 40))
                band = mask.crop(area)
                bands.append(band)
                raster = band.getbbox()
                assert raster, (item["text"], state)
                raster = [area[0]+raster[0], area[1]+raster[1], area[0]+raster[2], area[1]+raster[3]]
                l, b, r, t = run["ink_bounds"]
                predicted = [(x + l*scale)*dpi_scale, y_top - t*scale*dpi_scale,
                             (x + r*scale)*dpi_scale, y_top - b*scale*dpi_scale]
                ink_error = max(abs(a-b) for a, b in zip(predicted, raster))
                largest_ink_error = max(largest_ink_error, ink_error)
                assert ink_error < 2.5, (item["text"], predicted, raster)
            diff = ImageChops.difference(*bands).getbbox()
            assert bool(diff) == (item["text"] != "HH"), (item["text"], diff)
    return largest_width_error, largest_ink_error


def main():
    with TemporaryDirectory(prefix="typecase-check-") as tmp:
        d = Path(tmp)
        cfg = d / "build.json"
        command("init", "--font", FONT, "--words", EXAMPLE / "words.txt", "--session", cfg)
        out = d / "out"
        command("render", cfg, "--out", out)
        reopened = d / "reopened"
        command("render", out / "session.json", "--out", reopened)
        for name in ("proof.pdf", "metrics.json", "changes.tsv"):
            assert (SAVED / name).read_bytes() == (out / name).read_bytes() == (reopened / name).read_bytes(), name
        report = read(out / "metrics.json")
        assert report["sha256"] == hashlib.sha256(FONT.read_bytes()).hexdigest()
        samples = {s["text"]: s for s in report["samples"]}
        assert samples["AV"]["origin_deltas"] == [[0, 0], [-102, 0]]
        assert samples["HH"]["off"] == samples["HH"]["on"]
        assert len(samples["office AV"]["on"]["glyphs"]) < len("office AV")
        assert samples["A\u0301V"]["on"]["glyphs"][1]["cluster"] == 3
        lengths, inks = verify_paper(out / "proof.pdf", report)
        print("PASS  fresh render and reopened session match archived PDF + JSON byte-for-byte")
        print(f"PASS  12 shaped lengths vs Pillow/RAQM at 512 px/em; max error {lengths:.4f} px")
        print(f"PASS  12 A4 solid-lane ink boxes at 144 dpi; max edge error {inks:.3f} px")
        print("PASS  3 PDF ruler paths measure 25 mm; nonzero samples change pixels; HH masks identical")
        print("PASS  AV origins, HH identity, office ligature and UTF-8 accent cluster")

        base = read(cfg)
        for change, message in [
            ({"sha256": "0"*64}, "SHA-256"), ({"size_pt": -4}, "8 to 60"),
            ({"words": []}, "1 to 128"), ({"words": ["  "]}, "visible text"),
            ({"words": ["中文"]}, "Latin"), ({"words": ["☣"]}, "missing glyph"),
            ({"words": ["W"*50]}, "exceeds"), ({"features": {"kern": 1}}, "kern"),
            ({"version": 2}, "version"),
        ]:
            invalid = d / "bad.json"
            invalid.write_text(json.dumps(dict(base, **change)), encoding="utf-8")
            target = d / "should-not-exist"
            assert message in command("render", invalid, "--out", target, ok=False).stderr, change
            assert not target.exists() and not list(d.glob(".typecase-*")), change
        assert "already exists" in command("render", cfg, "--out", out, ok=False).stderr
        ligas_off = d / "no-ligatures.json"
        command("init", "--font", FONT, "--words", EXAMPLE / "words.txt", "--feature", "liga=0", "--session", ligas_off)
        command("render", ligas_off, "--out", d / "ligas-off")
        adjusted = read(d / "ligas-off/metrics.json")["samples"][3]
        assert len(adjusted["on"]["glyphs"]) == len(adjusted["off"]["glyphs"]) == len("office AV")
        with fitz.open(d / "ligas-off/proof.pdf") as pdf:
            assert all("liga=0" in page.get_text() for page in pdf)
        many = {f"a{i:03d}": i % 2 for i in range(750)}
        cfg.write_text(json.dumps(dict(base, features=many, words=["AV"])))
        command("render", cfg, "--out", d / "many")
        with fitz.open(d / "many/proof.pdf") as pdf:
            assert len(pdf) > 2 and "Full list on page 2" in pdf[0].get_text()
            words = " ".join(p.get_text() for p in pdf).split()
            assert all(f"{k}={v}" in words for k, v in many.items())
        print("PASS  overlay keys, fixed liga=0 and complete 750-feature paginated list")
        cfg.write_text(json.dumps(dict(base, words=["BC AV", "A\u0301V", "office"])))
        command("render", cfg, "--out", d / "mixed")
        mixed = read(d / "mixed/metrics.json")["samples"]
        local = mixed[0]["local_changes"]
        assert [row["advance"][0] for row in local] == [38, 0, 0, -102, 0]
        assert [row["origin"][0] for row in local] == [0, 38, 38, 38, -64]
        assert mixed[1]["local_changes"][0]["source"] == "A\u0301"
        assert mixed[2]["local_changes"][1]["source"] == "ff"
        with (d / "mixed/changes.tsv").open() as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        assert rows[-1]["source"] == "e" and int(rows[0]["advance_x"]) == 38
        with fitz.open(d / "mixed/proof.pdf") as pdf:
            assert "absolute movement 140 u" in pdf[0].get_text() and "net -64 u" in pdf[0].get_text()
        from local_changes import compare
        assert compare("A", {"glyphs": [{"gid": 1, "cluster": 0}]},
                       {"glyphs": [{"gid": 2, "cluster": 0}]}) is None
        print("PASS  mixed spacing +38/-102, carry-forward origin, cluster spans, TSV and proof totals")
        print("PASS  9 validation cases, output collision and explicit liga=0 in both passes")


if __name__ == "__main__":
    main()
