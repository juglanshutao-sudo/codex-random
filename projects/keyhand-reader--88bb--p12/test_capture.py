import os
from pathlib import Path
import select
import subprocess
import sys
import time
import unittest


@unittest.skipUnless(os.name == "posix", "interactive terminal capture uses POSIX terminals")
class TerminalTests(unittest.TestCase):
    def test_real_terminal_protocol_records_presses_and_releases(self):
        import json
        import pty
        import termios
        master, slave = pty.openpty()
        previous = termios.tcgetattr(slave)
        script = Path(__file__).with_name("reader.py")
        try:
            with subprocess.Popen([sys.executable, "-B", script, "record", "--id", "manual"],
                                  stdin=slave, stderr=slave, stdout=subprocess.PIPE) as proc:
                deadline = time.monotonic() + 3
                output = b""
                while b"Press Enter" not in output and time.monotonic() < deadline:
                    if select.select([master], [], [], .1)[0]:
                        output += os.read(master, 4096)
                    if proc.poll() is not None:
                        break
                self.assertIn(b"Press Enter", output)
                for packet in [b"\x1b[<0;8;12M", b"\x1b[<0;8;12m", b"\x1b[<0;9;13M", b"\x1b[<0;9;13m"]:
                    os.write(master, packet)
                    time.sleep(.035)
                os.write(master, b"\n")
                payload = json.loads(proc.communicate(timeout=3)[0])
                self.assertEqual(payload["id"], "manual")
                self.assertEqual(len(payload["ms"]), 3)
                self.assertTrue(all(5 <= x <= 1000 for x in payload["ms"]))
                self.assertEqual(termios.tcgetattr(slave), previous)
        finally:
            os.close(master)
            os.close(slave)
