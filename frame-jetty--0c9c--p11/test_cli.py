from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent

def run(*args, data=b''):
    return subprocess.run([sys.executable, '-B', str(ROOT/'framejetty.py'), *args], input=data, capture_output=True)


class CaptureCLI(unittest.TestCase):
    def test_chunk_range(self):
        for size in ('1267650600228229401496703205376', '16777217', '0'):
            result = run('inspect', '--chunk', size, data=b'\1\0')
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b'Traceback', result.stderr)
            self.assertEqual(result.stdout, b'')
        for size in ('1','16777216'):
            self.assertEqual(run('decode','--chunk',size,data=b'\2A\0').stdout,b'A')

    def test_records_preserve_empty_and_multiple_payloads(self):
        wire = bytes.fromhex('03ff0a00 0100 0242024300')
        archive = bytes.fromhex('00000002 ff0a 00000000 00000003 420043')
        decoded = run('decode','--records',data=wire)
        self.assertEqual((decoded.returncode,decoded.stdout,decoded.stderr),(0,archive,b''))
        encoded = run('encode','--records',data=archive)
        self.assertEqual((encoded.returncode,encoded.stdout,encoded.stderr),(0,wire,b''))

    def test_record_errors_preserve_completed_prefix(self):
        first = b'\0\0\0\1A'
        for tail, expected in [(b'\0\0',b'short length'),(b'\0\0\0\2Q',b'short payload'),
                              (b'\xff'*4,b'over limit')]:
            result = run('encode','--records',data=first+tail)
            self.assertEqual(result.returncode,1)
            self.assertIn(b'offset 5',result.stderr)
            self.assertIn(expected,result.stderr)
            self.assertEqual(result.stdout,b'\2A\0')

    def test_recovery_to_archive(self):
        captured = (ROOT/'examples/packets.cobs').read_bytes()
        result = run('decode','--records','--chunk','1',data=captured)
        self.assertEqual(result.returncode,1)
        recovered = run('encode','--records',data=result.stdout)
        self.assertEqual(recovered.stdout,(ROOT/'examples/clean.cobs').read_bytes())
