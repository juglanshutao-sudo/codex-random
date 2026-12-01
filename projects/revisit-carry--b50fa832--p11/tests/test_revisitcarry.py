import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import revisitcarry as rc
from tools.make_fixtures import BODY, DATE, IDS, URL, digest, gzip_member, record, response, revisit


class BundleTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.count = 0

    def run_export(self, files, seeds=(IDS[1],)):
        self.count += 1
        inputs = []
        for i, data in enumerate(files):
            path = self.base / f"part-{i}.warc"
            path.write_bytes(data)
            inputs.append(path)
        selection = self.base / "seeds"
        selection.write_text("\n".join(seeds) + "\n")
        out = self.base / str(self.count)
        with contextlib.redirect_stdout(io.StringIO()):
            result = rc.main(["export", "--seeds", str(selection), "--out", str(out), *map(str, inputs)])
        report = json.loads((out / "manifest.json").read_bytes())
        self.assertEqual(result, 0 if report["status"] == "ready" else 2)
        self.assertEqual((out / "subset.warc.gz").exists(), result == 0)
        return out, report

    def error(self, raw, expected, seed=IDS[1]):
        out, report = self.run_export(raw, [seed])
        self.assertFalse((out / "subset.warc.gz").exists())
        self.assertEqual(report["errors"][0]["code"], expected)
        return report["errors"][0]

    def test_chain_shared_origin_roundtrip_and_body(self):
        second = revisit(**{"WARC-Refers-To": IDS[0]})
        third = revisit(IDS[2], **{"WARC-Refers-To": IDS[1]})
        parts = [gzip_member(second) + gzip_member(third), response() + response(IDS[3], b"unselected")]
        out, manifest = self.run_export(parts, [IDS[2], IDS[1], IDS[2]])
        self.assertEqual(len(manifest["records"]), 3)
        self.assertEqual(sum(row["role"] == "seed" for row in manifest["records"]), 2)
        index, records, origins = rc.verify(out)
        self.assertEqual(origins[IDS[2]], IDS[0])
        duplicate, _ = self.run_export([(out / "subset.warc.gz").read_bytes()], [IDS[1], IDS[2]])
        self.assertEqual((out / "subset.warc.gz").read_bytes(), (duplicate / "subset.warc.gz").read_bytes())
        body = self.base / "body"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rc.main(["payload", str(out), "--id", IDS[2], "--out", str(body)]), 0)
        self.assertEqual(body.read_bytes(), BODY)

    def test_mixed_algorithms_and_fractional_date(self):
        newer = revisit(IDS[2], **{"WARC-Refers-To": IDS[1], "WARC-Payload-Digest": "sha256:"+hashlib.sha256(BODY).hexdigest()})
        middle = revisit(**{"WARC-Refers-To-Target-URI": "https://another.invalid/",
                            "WARC-Refers-To-Date": "2025-02-03T12:00:00.000000000Z"})
        out, m = self.run_export([newer + middle + response(**{"WARC-Target-URI": "https://another.invalid/"})], [IDS[2]])
        self.assertEqual(len(rc.verify(out)[1]), 3)
        self.assertEqual({e["method"] for e in m["edges"]}, {"record-id", "target-date-digest"})

    def test_digest_only_prior_same_target(self):
        rows = [response() + response(IDS[2], **{"WARC-Target-URI": "https://other.invalid/"})
                + response(IDS[3], **{"WARC-Date": "2025-03-01T00:00:00Z"}), revisit()]
        out, m = self.run_export(rows)
        self.assertEqual(m["edges"][0]["to"], IDS[0])
        self.assertEqual(len(rc.verify(out)[1]), 2)

    def test_ambiguous_fallback_and_duplicate_id(self):
        err = self.error([response() + response(IDS[2]) + revisit()], "ambiguous")
        self.assertEqual(len(err["candidates"]), 2)
        self.error([response() + response() + revisit(**{"WARC-Refers-To": IDS[0]})], "ambiguous")

    def test_dangling_explicit_reference_never_falls_back(self):
        self.error([revisit(**{"WARC-Refers-To": IDS[4]}) + response()], "missing")

    def test_tuple_conflicts_with_explicit_id(self):
        for field in ({"WARC-Refers-To-Target-URI": "https://elsewhere.invalid/", "WARC-Refers-To-Date": DATE},
                      {"WARC-Refers-To-Target-URI": URL, "WARC-Refers-To-Date": "2020-01-01T00:00:00Z"}):
            self.error([response() + revisit(**{"WARC-Refers-To": IDS[0], **field})], "conflict")

    def test_tuple_disambiguated_by_digest(self):
        out, m = self.run_export([response() + response(IDS[2], body=b"different")
                                  + revisit(**{"WARC-Refers-To-Target-URI": URL, "WARC-Refers-To-Date": DATE})])
        self.assertEqual(m["edges"][0]["to"], IDS[0])
        rc.verify(out)

    def test_bad_origin_declaration_and_bad_seed_digest(self):
        self.error([response(**{"WARC-Payload-Digest": digest(b"other")}) + revisit()], "invalid")
        self.error([response() + revisit(**{"WARC-Refers-To": IDS[0], "WARC-Payload-Digest": digest(b"other")})], "conflict")
        self.error([response() + revisit(**{"WARC-Payload-Digest": "sha1:AA"})], "invalid")

    def test_cycle_wrong_terminal_unsupported_profile_partial_ref(self):
        self.error([revisit(**{"WARC-Refers-To": IDS[2]}) + revisit(IDS[2], **{"WARC-Refers-To": IDS[1]})], "cycle")
        self.error([revisit(**{"WARC-Refers-To": IDS[0]}) + record("metadata", IDS[0], b"hello")], "unsupported")
        self.error([revisit(**{"WARC-Profile": "http://example.invalid/other"})], "unsupported")
        self.error([revisit(**{"WARC-Refers-To-Date": DATE})], "invalid")

    def test_chain_mismatch_is_not_hidden_by_cache(self):
        self.error([response() + revisit(**{"WARC-Refers-To": IDS[0]}) +
                    revisit(IDS[2], **{"WARC-Refers-To": IDS[1], "WARC-Payload-Digest": digest(b"other")})],
                   "conflict", IDS[2])

    def test_opaque_selected_and_missing_seed(self):
        out, _ = self.run_export([record("metadata", IDS[0], b"hello")], [IDS[0]])
        self.assertEqual(len(rc.verify(out)[1]), 1)
        self.error([response()], "missing", IDS[4])

    def test_input_damage_and_segmentation(self):
        self.error([gzip_member(response())[:-4]], "input")
        self.error([response()[:-3]], "input")
        self.error([response().replace(b"WARC-Date:", b"Content-Length: 1\r\nWARC-Date:")], "input")
        self.error([response(**{"WARC-Segment-Number": "1"})], "invalid", IDS[0])
        self.error([response(**{"WARC-Truncated": "disconnect"})], "invalid", IDS[0])

    def test_manifest_or_archive_damage(self):
        out, m = self.run_export([response() + revisit()])
        m["records"][0]["member_bytes"] += 1
        rc.dump(out / "manifest.json", m)
        with self.assertRaises(ValueError):
            rc.verify(out)
        with (out / "subset.warc.gz").open("ab") as f:
            f.write(b"x")
        with self.assertRaisesRegex(ValueError, "checksum"):
            rc.verify(out)

    def test_large_compressible_member(self):
        raw = response(body=b"0000" * 409600)
        out, _ = self.run_export([raw], [IDS[0]])
        self.assertEqual(rc.verify(out)[1][IDS[0]].body_length, 1638400)

    def test_existing_bundle_preserved(self):
        out, _ = self.run_export([response()], [IDS[0]])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(rc.main(["export", str(self.base/"part-0.warc"), "--seeds", str(self.base/"seeds"),
                                      "--out", str(out)]), 2)
        rc.verify(out)


if __name__ == "__main__":
    unittest.main()
