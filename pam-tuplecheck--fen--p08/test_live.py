import io
import select
import subprocess
import sys
import unittest


class LiveOutput(unittest.TestCase):
    def test_frame_result_available_while_input_remains_open(self):
        frame = b'P7\nWIDTH 1\nHEIGHT 1\nDEPTH 1\nMAXVAL 255\nENDHDR\n\x92'
        with subprocess.Popen([sys.executable, 'tuplecheck.py', 'inspect', '-'],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
            try:
                child.stdin.write(frame)
                child.stdin.flush()
                self.assertTrue(select.select([child.stdout], [], [], 2)[0], 'frame blocked on EOF')
                self.assertIn(b'"minimum":[146]', child.stdout.readline())
            finally:
                child.stdin.close()
                child.wait(timeout=5)
