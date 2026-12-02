"""Offline artifact + regression verification. Every CLI example uses real font bytes."""
import io
import itertools
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fontTools.ttLib import TTFont
from fontTools.ttLib.sfnt import SFNTReader

import experiment
from census import minimum_cover
from make_fixtures import generate, make_face
from probe_v0 import main as v0
from contextlib import redirect_stdout


ROOT = Path(__file__).resolve().parent


def cli(*args, ok=True):
    result = subprocess.run([sys.executable, "-B", "typecase.py", *map(str, args)], cwd=ROOT,
                            text=True, capture_output=True, encoding="utf-8")
    if (result.returncode == 0) != ok:
        raise AssertionError((result.args, result.returncode, result.stdout, result.stderr))
    if not ok:
        assert result.returncode == 2 and "Traceback" not in result.stderr, result.stderr
        return result.stderr
    return json.loads(result.stdout) if result.stdout else None


def fonts(ids):
    return list(itertools.chain.from_iterable(("--font", f"{n}=fixtures/{n}.ttf") for n in ids))


class TypecaseTest(unittest.TestCase):
    def test_fixture_bytes_and_zero_mapping(self):
        with tempfile.TemporaryDirectory() as name:
            generate(Path(name))
            for path in (ROOT / "fixtures").glob("*.ttf"):
                self.assertEqual(path.read_bytes(), (Path(name) / path.name).read_bytes())
        with (ROOT / "fixtures/Edge.ttf").open("rb") as f:
            cmap = SFNTReader(f)["cmap"]
        for i in range(struct.unpack_from(">H", cmap, 2)[0]):
            platform, enc, off = struct.unpack_from(">HHI", cmap, 4 + i * 8)
            if (platform, enc) == (3, 10):
                self.assertEqual(struct.unpack_from(">H", cmap, off)[0], 12)
                groups = struct.unpack_from(">I", cmap, off + 12)[0]
                values = [struct.unpack_from(">III", cmap, off + 16 + 12 * j) for j in range(groups)]
                self.assertIn((88, 88, 0), values)
                break
        else:
            self.fail("format 12 missing")
        with TTFont(ROOT / "fixtures/Edge.ttf") as font:
            glyph = font.getBestCmap()[32]
            self.assertGreater(font.getGlyphID(glyph), 0)
            self.assertEqual(font["glyf"][glyph].numberOfContours, 0)

    def test_saved_probe_and_trials(self):
        out = io.StringIO()
        # Inspect the committed files without modifying them.
        import probe_v0
        from unittest.mock import patch
        with patch.object(probe_v0, "generate"), redirect_stdout(out):
            v0()
        self.assertEqual(out.getvalue(), (ROOT / "evidence/v0.json").read_text())
        out = io.StringIO()
        experiment.write(out)
        self.assertEqual(out.getvalue(), (ROOT / "evidence/trials.csv").read_text())

    def test_oracle_all_three_by_three(self):
        for masks in itertools.product(range(8), repeat=3):
            expected = experiment.oracle(masks)
            actual, result = minimum_cover(masks, 100)
            self.assertEqual((actual, result["status"]), (expected, "optimal"))
            for budget in (0, 1, 2, 3):
                partial, limited = minimum_cover(masks, budget)
                self.assertLessEqual(limited["lower_bound"], len(expected))
                self.assertLessEqual(len(expected), len(partial))
                if limited["status"] == "optimal":
                    self.assertEqual(partial, expected)

    def test_known_trap_and_determinism(self):
        report = cli("solve", "--text", "abcdef!", *fonts("ABC"))
        self.assertEqual(report, json.loads((ROOT / "examples/trap.json").read_text()))
        self.assertEqual(report["unresolved"], ["U+0021"])
        for order in ("CDBA", "BADC", "DBCA"):
            tied = cli("solve", "--text", "abcdef!", *fonts(order))
            self.assertEqual(tied["selected"], ["B", "C"])
            if order == "CDBA":
                expected = tied
            else:
                self.assertEqual(tied, expected)
        check = cli("verify", "examples/trap.json", "--text", "abcdef!", *fonts("BAC"))
        self.assertEqual(check, json.loads((ROOT / "evidence/trap-verification.json").read_text()))
        self.assertEqual(check["optimality_check"]["lexicographic_optimum"], ["B", "C"])

    def test_scalar_policy(self):
        report = cli("solve", "--text", " e\u0301🙂X", "--nodes", 0, *fonts(["Edge"]))
        self.assertEqual(report, json.loads((ROOT / "examples/scalars.json").read_text()))
        self.assertEqual(report["unresolved"], ["U+0058"])
        self.assertEqual(report["candidates"][0]["requested_hits"], 4)
        normalized = cli("solve", "--text", "e\u0301", "--normalize", "NFC", *fonts(["Edge"]))
        self.assertEqual(normalized["unresolved"], ["U+00E9"])
        controls = cli("solve", "--text", "\n\uFE0F", *fonts(["Edge"]))
        self.assertEqual(controls["unresolved"], ["U+000A", "U+FE0F"])
        empty = cli("solve", "--text", "", *fonts(["Edge"]))
        self.assertEqual((empty["optimization"]["status"], empty["selected"]), ("optimal", []))
        conflict = cli("solve", "--text", "AB🙂", *fonts(["Legacy", "Conflict"]))
        self.assertIsNone(conflict["candidates"][1]["preferred_cmap"])
        self.assertEqual(conflict["unresolved"], ["U+0041"])
        self.assertEqual(conflict["selected"], ["Conflict"])

    def test_text_and_repertoire_inputs(self):
        with tempfile.TemporaryDirectory() as name:
            p = Path(name) / "input"
            p.write_bytes(b"a\r\n")
            raw = cli("solve", "--text-file", p, *fonts("A"))
            self.assertEqual(raw["requested"], ["U+000A", "U+000D", "U+0061"])
            p.write_text("U+0061..U+0063, U+0062\n# corpus\nU+1f642")
            raw = cli("solve", "--repertoire", p, *fonts("A"))
            self.assertEqual(raw["requested"], ["U+0061", "U+0062", "U+0063", "U+1F642"])
            cli("solve", "--repertoire", p, "--normalize", "NFC", *fonts("A"), ok=False)
            for entry in ("U+D800", "U+D7FF..U+E000", "U+110000", "U+62..U+61", "D835", "U+0000..U+2FFF"):
                p.write_text(entry)
                cli("solve", "--repertoire", p, *fonts("A"), ok=False)
            p.write_bytes(bytes([0xff]))
            cli("solve", "--text-file", p, *fonts("A"), ok=False)

    def test_bounded_incumbent_gap_on_real_fonts(self):
        masks = [445, 218, 812, 405, 215, 238, 241, 67]
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            args = []
            for i, mask in enumerate(masks):
                make_face(folder, str(i), [65+b for b in range(10) if mask & 1 << b])
                args.extend(["--font", f"{i}={folder}/{i}.ttf"])
            reportpath = folder / "limited.json"
            cli("solve", "--text", "ABCDEFGHIJ", "--nodes", 3, "--output", reportpath, *args)
            report = json.loads(reportpath.read_text())
            self.assertEqual(report["selected"], ["0", "1", "2"])
            self.assertEqual((report["optimization"]["status"], report["optimization"]["lower_bound"]),
                             ("incomplete", 2))
            checked = cli("verify", reportpath, *args)
            self.assertEqual(checked["optimality_check"]["lexicographic_optimum"], ["2", "4"])
            ranked = cli("solve", "--text", "ABCDEFGHIJ", "--nodes", 3,
                         "--ranked-order", "2,4,0,1,3,5,6,7", *args)
            comparison = ranked["ranked_comparison"]
            self.assertEqual(ranked["optimization"]["status"], "incomplete")
            self.assertEqual(comparison["retained"], ["2", "4"])
            self.assertEqual(comparison["count_delta_vs_incumbent"], -1)
            self.assertEqual(comparison["excess_over_minimum_bounds"], [0, 0])


    def test_authenticated_and_tampered_evidence(self):
        sample_args = ["--signature", "examples/trap.ed25519", "--trusted-key", "examples/demo-public.pem"]
        self.assertEqual(cli("verify", "examples/trap.json", *sample_args, *fonts("ABC"))["signature"],
                         "trusted key verified")
        with tempfile.TemporaryDirectory() as name:
            d = Path(name)
            priv, pub, sig, output = [d / n for n in ("private", "public", "sig", "report")]
            key = Ed25519PrivateKey.generate()
            priv.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
            pub.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,
                                                         serialization.PublicFormat.SubjectPublicKeyInfo))
            cli("solve", "--text", "abcdef!", "--output", output, "--sign-key", priv, "--signature", sig, *fonts("ABC"))
            verify = ["verify", output, "--signature", sig, "--trusted-key", pub, *fonts("ABC")]
            cli(*verify)
            cli("verify", output, *sample_args[:2], "--trusted-key", pub, *fonts("ABC"), ok=False)
            cli("verify", output, "--text", "abcdef", *fonts("ABC"), ok=False)
            for field in ("candidates", "witnesses", "unresolved", "selected", "optimization"):
                content = json.loads((ROOT / "examples/trap.json").read_bytes())
                if field == "candidates":
                    content[field][0]["sha256"] = "0" * 64
                elif field == "witnesses":
                    content[field][0]["membership_gids"]["C"] = 1
                elif field == "optimization":
                    content[field]["lower_bound"] = 1
                else:
                    content[field] = []
                output.write_text(json.dumps(content))
                cli(*verify, ok=False)
                cli("verify", output, *fonts("ABC"), ok=False)
            with (ROOT / "fixtures/A.ttf").open("rb") as stream:
                (d / "changed.ttf").write_bytes(stream.read() + b"changed")
            cli("verify", "examples/trap.json", "--font", f"A={d}/changed.ttf", *fonts("BC"), ok=False)

    def test_rejection_and_large_oracle_boundary(self):
        cli("solve", "--text", "a", "--font", "Bad=examples/trap.json", ok=False)
        cli("solve", "--text", "a", "--font", "Bad=/missing/typecase", ok=False)
        cli("solve", "--text", "a", "--nodes", -1, *fonts("A"), ok=False)
        cli("solve", "--text", "a", "--output", "fixtures/A.ttf", *fonts("A"), ok=False)
        cli("solve", "--text", "a", *fonts("AA"), ok=False)
        with tempfile.TemporaryDirectory() as name:
            p = Path(name) / "report"
            args = list(itertools.chain.from_iterable(("--font", f"F{i:02}=fixtures/A.ttf") for i in range(13)))
            cli("solve", "--text", "a", "--output", p, *args)
            self.assertEqual(cli("verify", p, *args)["optimality_check"]["method"], "bounded solver replay")

    def test_signed_publication_and_aliases(self):
        with tempfile.TemporaryDirectory() as name:
            d = Path(name)
            priv, pub, sig, output = [d / n for n in ("private", "public", "sig", "report")]
            key = Ed25519PrivateKey.generate()
            priv.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
            pub.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,
                                                         serialization.PublicFormat.SubjectPublicKeyInfo))
            def save(text, report_path=output, sig_path=sig, ok=True):
                cli("solve", "--text", text, "--output", report_path, "--sign-key", priv,
                    "--signature", sig_path, *fonts("A"), ok=ok)
            def check(text):
                cli("verify", output, "--text", text, "--trusted-key", pub, "--signature", sig, *fonts("A"))
            save("a")
            check("a")
            before = output.read_bytes(), sig.read_bytes()
            save("b", d / "missing" / "report", ok=False)
            save("b", sig_path=d, ok=False)
            link = d / "alias"
            for path in (output, sig, priv):
                link.symlink_to(path)
                if path == sig:
                    save("b", report_path=link, ok=False)
                else:
                    save("b", sig_path=link, ok=False)
                link.unlink()
                os.link(path, link)
                if path == sig:
                    save("b", report_path=link, ok=False)
                else:
                    save("b", sig_path=link, ok=False)
                link.unlink()
            self.assertEqual((output.read_bytes(), sig.read_bytes()), before)
            check("a")
            save("b")
            check("b")

    def test_failed_second_replacement_rolls_back(self):
        from publishing import publish
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as name:
            d = Path(name)
            report, sig = d / "report", d / "signature"
            sig.write_bytes(b"prior signature")
            replace = os.replace
            def fail_signature(src, dest):
                if dest == sig:
                    raise OSError("injected second replacement failure")
                replace(src, dest)
            for existed in (False, True):
                if existed:
                    report.write_bytes(b"prior report")
                with patch("publishing.os.replace", side_effect=fail_signature), self.assertRaises(OSError):
                    publish([(report, b"next report"), (sig, b"next signature")], [])
                self.assertEqual(report.exists(), existed)
                if existed:
                    self.assertEqual(report.read_bytes(), b"prior report")
                self.assertEqual(sig.read_bytes(), b"prior signature")
                self.assertEqual(list(d.glob(".typecase-*")), [])

    def test_concurrent_signed_writers(self):
        if os.name != "posix":
            self.skipTest("cross-process directory locks use POSIX flock")
        with tempfile.TemporaryDirectory() as name:
            d = Path(name)
            priv, pub, report, sig = [d / n for n in ("key", "pub", "report", "sig")]
            key = Ed25519PrivateKey.generate()
            priv.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
            pub.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,
                                                         serialization.PublicFormat.SubjectPublicKeyInfo))
            args = [sys.executable, "-B", "typecase.py", "solve", "--output", str(report),
                    "--sign-key", str(priv), "--signature", str(sig), *fonts("A")]
            writers = [subprocess.Popen([*args, "--text", s], cwd=ROOT) for s in ["a", "b", "c", "d"]]
            for writer in writers:
                self.assertEqual(writer.wait(timeout=15), 0)
            cli("verify", report, "--trusted-key", pub, "--signature", sig, *fonts("A"))

    def test_ranked_example_and_invalid_orders(self):
        report = cli("solve", "--text", "abcdef!", "--ranked-order", "A,D,B,C", *fonts("DCBA"))
        self.assertEqual(report, json.loads((ROOT / "examples/ranked.json").read_bytes()))
        self.assertEqual(report["ranked_comparison"]["retained"], ["A", "D", "C"])
        check = cli("verify", "examples/ranked.json", "--text", "abcdef!", "--ranked-order", "A,D,B,C", *fonts("ABCD"))
        self.assertEqual(check, json.loads((ROOT / "evidence/ranked-verification.json").read_bytes()))
        cli("verify", "examples/ranked.json", "--ranked-order", "A,B,D,C", *fonts("ABCD"), ok=False)
        for order in ("A,D,B,B", "A,B,C", "A,B,C,E", ""):
            cli("solve", "--text", "a", "--ranked-order", order, *fonts("ABCD"), ok=False)
        empty = cli("solve", "--text", "", "--ranked-order", "C,B,A", *fonts("ABC"))
        self.assertEqual(empty["ranked_comparison"]["excess_over_minimum_bounds"], [0, 0])
        self.assertEqual(empty["ranked_comparison"]["retained"], [])
        with tempfile.TemporaryDirectory() as name:
            p = Path(name) / "ranked.json"
            report["ranked_comparison"]["first_provider_changes"] = []
            p.write_text(json.dumps(report))
            cli("verify", p, *fonts("ABCD"), ok=False)

    def test_ranked_first_provider_oracle(self):
        from census import load_faces, make_report, parse_paths
        from ranked_orders import write
        out = io.StringIO()
        write(out)
        self.assertEqual(out.getvalue(), (ROOT / "evidence/ranked-orders.csv").read_text())
        points = sorted(map(ord, "abcdef!"))
        paths = parse_paths([f"{n}=fixtures/{n}.ttf" for n in "ABCD"])
        faces = load_faces(paths, points)
        known = {"A": "abcd", "B": "abe", "C": "cdf", "D": "abe"}
        for order in itertools.permutations(paths):
            report = make_report(faces, points, "literal", 10000, list(order))
            comparison = report["ranked_comparison"]
            expected_change = {}
            first_hits = {n: [] for n in order}
            for cp in points:
                hits = [n for n in order if chr(cp) in known[n]]
                if hits:
                    first, selected_first = hits[0], next(n for n in hits if n in ["B", "C"])
                    cp_label = f"U+{cp:04X}"
                    first_hits[first].append(cp_label)
                    if first != selected_first:
                        expected_change.setdefault((first, selected_first), []).append(cp_label)
            returned = {(r["ranked"], r["selected"]): r["scalars"] for r in comparison["first_provider_changes"]}
            self.assertEqual(returned, expected_change)
            self.assertEqual({r["id"]: r["new_scalars"] for r in comparison["faces"]}, first_hits)
            retained = [n for n in order if first_hits[n]]
            self.assertEqual(comparison["retained"], retained)
            self.assertEqual(comparison["excess_over_minimum_bounds"], [len(retained)-2]*2)

    def test_installed_smoke_when_available(self):
        path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        if not path.is_file():
            self.skipTest("optional system DejaVu Sans unavailable")
        import hashlib
        if hashlib.sha256(path.read_bytes()).hexdigest() != json.loads(
                (ROOT / "evidence/installed-smoke.json").read_bytes())["candidates"][0]["sha256"]:
            self.skipTest("system DejaVu Sans is a different release")
        cli("verify", "evidence/installed-smoke.json", "--text", "Aé́🙂", "--font", f"DejaVu={path}")


if __name__ == "__main__":
    os.chdir(ROOT)
    unittest.main(verbosity=2)
