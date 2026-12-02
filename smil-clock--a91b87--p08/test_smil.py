import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from smil_clock import compile_book, read_document

HERE = Path(__file__).resolve().parent
DOCS = ["examples/01.smil", "examples/part-two/02.smil"]


class XmlTests(unittest.TestCase):
    def document(self, body):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "chapter.smil"
        path.write_text(f"<smil><body>{body}</body></smil>", encoding="utf-8")
        return path

    def test_equal_basenames_are_distinct_in_different_directories(self):
        audio = '<audio src="take.mp3" clipBegin="0" clipEnd="1"/>'
        book = compile_book([self.document(audio), self.document(audio)])
        self.assertEqual(len(book.by_source), 2)

    def test_xml_namespace_and_encoded_name(self):
        book = compile_book([HERE / p for p in DOCS])
        a = book.clips[0].source
        self.assertTrue(a.endswith("reader A.mp3"))
        self.assertEqual([x["occurrence"] for x in book.locate(a, 11500000)], [1, 3])

    def test_duration_may_be_verified_on_nested_sequence(self):
        xml = '<par endsync="last"><text src="p.txt"/><seq dur="2ms">' + (
            '<audio src="ch.mp3" clipBegin="1ms" clipEnd="2ms"/>' * 2) + '</seq></par>'
        self.assertEqual(compile_book([self.document(xml)]).duration, 2000)

    def test_rejects_unsupported_presentation_instead_of_flattening(self):
        a = '<audio src="a" clipBegin="0" clipEnd="1"/>'
        for body in (f'<par>{a}{a}</par>', f'<seq repeatCount="2">{a}</seq>',
                     f'<seq dur="3">{a}</seq>', '<par><text src="text.xml"/></par>',
                     f'<switch>{a}</switch>', f'<seq xml:base="x/">{a}</seq>',
                     '<audio src="a" clipEnd="1"/>', '<audio src="a" clipBegin="2" clipEnd="1"/>',
                     '<audio src="https://example.org/a.mp3" clipBegin="0" clipEnd="1"/>',
                     '<other:audio xmlns:other="urn:other" src="a" clipBegin="0" clipEnd="1"/>'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                read_document(self.document(body))


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", "smil_clock.py", *args], cwd=HERE,
                              capture_output=True, text=True)

    def test_unknown_xml_encoding_is_input_error(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'unknown.smil'
            path.write_bytes(b'<?xml version="1.0" encoding="unknown-codec"?><smil><body/></smil>')
            result = self.run_cli('ledger', str(path))
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, '')
            self.assertNotIn('Traceback', result.stderr)

    def test_clip_list_spans_seams_without_merging_repeated_sources(self):
        result = self.run_cli('excerpt', '1.5', '3.5', *DOCS)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)['parts']
        self.assertEqual([(r['occurrence'], r['book_begin_us'], r['book_end_us']) for r in rows],
                         [(1, 1500000, 2000000), (2, 2000000, 3000000), (3, 3000000, 3500000)])
        self.assertEqual([(r['begin_us'], r['end_us']) for r in rows],
                         [(11500000, 12000000), (1000000, 2000000), (11000000, 11500000)])
        for a, b in [('2', '2'), ('4', '3'), ('2', '90')]:
            self.assertEqual(self.run_cli('excerpt', a, b, *DOCS).returncode, 2)

    def test_demo_evidence(self):
        cases = [("ledger", ["ledger"]), ("seek", ["seek", "2"]),
                 ("locate", ["locate", "examples/media/reader A.mp3", "11.5"])]
        for name, args in cases:
            with self.subTest(name=name):
                result = self.run_cli(*args, *DOCS)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, (HERE / "evidence" / f"{name}.json").read_text())

    def test_source_jumps_and_actual_boundaries(self):
        data = json.loads(self.run_cli("ledger", *DOCS).stdout)
        self.assertEqual(data["duration_us"], 5750000)
        self.assertEqual([r["source_jump_us"] for r in data["clips"]], [None,None,-1000000,2250000])
        for t, occurrence in [("2", 2), ("3", 3), ("4.999999", 3), ("5", 4)]:
            self.assertEqual(json.loads(self.run_cli("seek", t, *DOCS).stdout)["occurrence"], occurrence)

    def test_local_gap_and_unknown_source(self):
        for name, known in [("examples/media/reader A.mp3", True), ("missing", False)]:
            answer = json.loads(self.run_cli("locate", name, "14", *DOCS).stdout)
            self.assertEqual(answer["matches"], [])
            self.assertEqual(answer["source_known"], known)

    def test_document_order_is_explicit(self):
        answer = json.loads(self.run_cli("seek", "0", *reversed(DOCS)).stdout)
        self.assertEqual(answer["source_us"], 11000000)
        self.assertEqual(answer["anchor"], "reprise")

    def test_error_is_atomic_and_actionable(self):
        for args in [("seek", "5.75", *DOCS), ("ledger", *DOCS, "missing.smil")]:
            result = self.run_cli(*args)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertTrue(result.stderr.startswith("smil-clock:"))
