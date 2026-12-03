import argparse
from contextlib import contextmanager
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mint import Board, SaveSession, encoded, start_game


class SaveTests(unittest.TestCase):
    def test_collision_resume_and_parallel_turn(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "game.json"
            a = argparse.Namespace(resume=None, save=target, limit=9, moves=[4])
            board, first = start_game(a)
            original = target.read_bytes()
            with self.assertRaisesRegex(ValueError, "文件已存在"):
                start_game(a)
            self.assertEqual(original, target.read_bytes())
            a.resume = target
            other, second = start_game(a)
            self.assertEqual(original, target.read_bytes())
            board.play(5)
            first.commit(board)
            other.play(7)
            with self.assertRaisesRegex(ValueError, "已改变"):
                second.commit(other)
            self.assertEqual(target.read_bytes(), encoded(board.record()))

    def test_failed_publication_preserves_previous_bytes(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "game.json"
            board = Board(9)
            session = SaveSession(target, board)
            initial = target.read_bytes()
            board.play(4)
            for operation in ["os.fsync", "os.replace"]:
                with patch(operation, side_effect=OSError("simulated write failure")):
                    with self.assertRaises(OSError):
                        session.commit(board)
                self.assertEqual(target.read_bytes(), initial)
                self.assertEqual(list(target.parent.iterdir()), [target])
            session.commit(board)
            self.assertEqual(target.read_bytes(), encoded(board.record()))

    def test_disk_error_after_partial_temporary_write(self):
        fdopen = os.fdopen

        @contextmanager
        def disk_full(fd, mode):
            with fdopen(fd, mode) as stream:
                class PartialWrite:
                    def write(self, payload):
                        stream.write(payload[:9])
                        stream.flush()
                        raise OSError("simulated full disk")
                yield PartialWrite()

        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "game.json"
            board = Board(9)
            session = SaveSession(target, board)
            original = target.read_bytes()
            board.play(4)
            with patch("os.fdopen", disk_full), self.assertRaisesRegex(OSError, "full disk"):
                session.commit(board)
            self.assertEqual(target.read_bytes(), original)
            self.assertEqual(list(target.parent.iterdir()), [target])

    def test_copy_and_missing_directory(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "game.json"
            board = Board(9)
            SaveSession(target, board)
            dest = Path(tmp) / "fork.json"
            a = argparse.Namespace(resume=target, save=dest)
            fork, _ = start_game(a)
            self.assertEqual(fork.record(), board.record())
            self.assertEqual(dest.read_bytes(), target.read_bytes())
            with self.assertRaises(FileNotFoundError):
                SaveSession(Path(tmp) / "absent" / "game.json", board)
