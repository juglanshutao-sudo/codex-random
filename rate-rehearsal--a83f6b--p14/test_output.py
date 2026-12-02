import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rate import write_proof


class OutputTests(unittest.TestCase):
    def test_closed_before_replace_and_cleanup_on_failure(self):
        factory = tempfile.NamedTemporaryFile
        replace = os.replace
        handles = []

        def track(**kwargs):
            handle = factory(**kwargs)
            handles.append(handle)
            return handle

        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            source = folder / "graph.json"
            target = folder / "proof.json"
            source.write_text("graph")
            target.write_text("previous")

            def reject(src, dst):
                self.assertTrue(handles[-1].closed, "temporary writer is still open at replace")
                raise PermissionError("simulated filesystem denial")

            def allow(src, dst):
                self.assertTrue(handles[-1].closed)
                replace(src, dst)

            with patch("rate.tempfile.NamedTemporaryFile", side_effect=track):
                with patch("rate.os.replace", side_effect=reject):
                    with self.assertRaisesRegex(PermissionError, "simulated"):
                        write_proof(target, {"value": 7}, source)
                self.assertEqual(target.read_text(), "previous")
                self.assertEqual(set(folder.iterdir()), {source, target})
                with patch("rate.os.replace", side_effect=allow):
                    write_proof(target, {"value": 7}, source)
                self.assertIn('"value": 7', target.read_text())
                self.assertEqual(set(folder.iterdir()), {source, target})
