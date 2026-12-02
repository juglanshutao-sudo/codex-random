import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Files(unittest.TestCase):
    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", "-m", "folio", *args], capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def test_end_to_end_and_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp, "exchange")
            subprocess.run(["sh", "examples/exchange.sh", str(out)], check=True, capture_output=True)
            state = out / "witness.json"
            before = state.read_bytes()
            packet = out / "bad.json"
            packet.write_text('{"format":1,"format":2}')
            self.cli("import", state, packet, ok=False)
            self.cli("new", state, "--actor", "x", ok=False)
            self.cli("fork", state, out / "z", "--actor", "lin", ok=False)
            self.cli("insert", state, "8", "x", ok=False)
            self.assertEqual(before, state.read_bytes())
            self.assertEqual(json.loads(self.cli("inspect", state))["text"], "甲梅林")

    def test_one_transaction_for_scattered_mail(self):
        with tempfile.TemporaryDirectory() as folder:
            work=Path(folder)
            logs=Path('examples/replay')
            seed,lin,mei=(logs/n for n in ('base-log.json','lin-delta.json','mei-delta.json'))
            snapshot=work/'reader.json'
            self.cli('new',snapshot,'--doc','harbor-notes','--actor','reader')
            before=snapshot.read_bytes()
            conflicted=json.loads(lin.read_text())
            conflicted['ops'][0]['char']='X'
            bad=work/'conflict.json'
            bad.write_text(json.dumps(conflicted))
            self.cli('import',snapshot,mei,lin,seed,bad,ok=False)
            self.assertEqual(before,snapshot.read_bytes())
            self.cli('import',snapshot,mei,lin,seed,mei)
            self.assertEqual(self.cli('text',snapshot).decode(),'甲梅林')
            self.assertFalse(json.loads(self.cli('inspect',snapshot))['pending'])

    def test_storage_concurrent_edits_and_source_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp, "doc.json")
            source = Path(tmp, "source.txt")
            source.write_bytes("一\r\n🦦".encode())
            self.cli("new", state, "--actor", "me", "--text-file", source)
            self.assertEqual(self.cli("text", state), source.read_bytes())
            procs = [subprocess.Popen([sys.executable, "-B", "-m", "folio", "insert", state, "0", ch],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE) for ch in "ABCD"]
            for proc in procs:
                _, err = proc.communicate()
                self.assertEqual(proc.returncode, 0, err)
            text = self.cli("text", state).decode()
            self.assertEqual(sorted(text[:4]), list("ABCD"))
            self.assertEqual(text[4:].encode(), source.read_bytes())
