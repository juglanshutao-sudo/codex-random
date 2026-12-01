"""Offline release checks with pinned writer fixtures and malformed copies."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from probate import inspect
from checksum import checksum

def cli(*args):
    return subprocess.run([sys.executable, "-B", "grid_probate.py", *map(str,args)],
                          text=True, capture_output=True)


def flip(data, ix):
    return data[:ix] + bytes([data[ix] ^ 1]) + data[ix+1:]


def extension(code, body):
    return struct.pack("<4sHH", code, len(body), checksum(body))+body+b"\0"


def main():
    oracles = [json.loads(line) for line in Path("evidence/oracle.jsonl").read_text().splitlines()]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for oracle in oracles:
            path = Path("samples") / oracle["file"]
            data = path.read_bytes()
            out = work / "audit.json"
            process = cli(path, "--json", "-o", out)
            assert process.returncode == 0, process.stderr
            audit = json.loads(out.read_text())
            assert audit["sha256"] == oracle["sha256"] == hashlib.sha256(data).hexdigest()
            values = {entry["name"]:entry["computed"] for entry in audit["checks"]}
            assert all(c["ok"] for c in audit["checks"]) and len(values) == 7
            assert values["global"] == oracle["global_cksum"] and values["CIB"] == oracle["cib"]
            assert audit["fields"][0]["text"] == oracle["title"]
            for direction, expected in zip("AD",[oracle["across"], oracle["down"]]):
                assert [int(c["id"][:-1]) for c in audit["slots"] if c["id"][-1]==direction] == expected
            assert audit["slots"][0]["crossings"] == [
                dict(position=1,slot="1D",other_position=1), dict(position=2,slot="2D",other_position=1)]
            assert audit["numbers"] == [["#","1","2"],["3","",""],["4","",""]]
            print(f'reopened {path.name}: {audit["header"]["encoding"]}, global {values["global"]:04x}, 6 mapped clues')
        path = Path("samples/corner-1.3.puz")
        data = path.read_bytes()
        assert cli(path,"-o",path).returncode == 2 and path.read_bytes() == data
        alias = work/"alias"
        alias.symlink_to(path.resolve())
        assert cli(path,"-o",alias).returncode == 2 and path.read_bytes() == data
        print("input file and symlink alias preserved")
        for offset, expected in [(57, ["masked.solution","global"]), (66, ["masked.fill","global"]),
                                 (101, ["masked.text","global"]), (22, ["masked.fill"]), (245, ["GEXT@236"])]:
            changed = work/"drift.puz"
            changed.write_bytes(flip(data,offset))
            process = cli(changed, "--json", "-o",out)
            assert process.returncode == 1
            report = json.loads(out.read_text())
            bad = [c["name"] for c in report["checks"] if not c["ok"]]
            assert bad == expected and len(report["slots"]) == 6
            print(f'drift @{offset}: {", ".join(bad)} failed, map retained')
        required_core = 236
        for n in range(len(data)):
            report = inspect(data[:n])
            assert report["status"] == ("ok" if n==required_core else "invalid"), n
        print("all 254 strict prefixes checked; only complete core at byte 236 survives")
        old = Path("samples/corner-1.2.puz").read_bytes()
        assert inspect(flip(old,211))["status"] == "ok"
        assert inspect(flip(data,211))["status"] == "invalid"
        count = bytearray(data)
        count[50:52] = struct.pack("<H",5)
        count = count[:191] + count[205:]
        mismatch = inspect(bytes(count))
        assert any(f["code"]=="clue_count" for f in mismatch["findings"])
        assert len(mismatch["slots"])==6 and all(s["clue"] is None for s in mismatch["slots"])
        print("1.2 / 1.3 notes divergence and unequal clue count confirmed")
        rebus = extension(b"GRBS", b"\0\x02"+bytes(7))
        table = extension(b"RTBL",b" 1:AT;")
        report = inspect(data+rebus+table)
        assert report["status"]=="ok" and report["rebus_cells"]==[dict(row=1,col=2,key=1,text="AT")]
        assert inspect(data+table+rebus)["rebus_cells"]==report["rebus_cells"]
        assert any(f["code"]=="rebus_reference" for f in inspect(data+rebus)["findings"])
        assert any(f["code"]=="duplicate" for f in inspect(data+table+table)["findings"])
        for body, code in [(b"junk","rebus_entry"),(b"0:X;0:Y;","rebus_key"),(b"999:W;","rebus_key")]:
            assert any(f["code"]==code for f in inspect(data+extension(b"RTBL",body))["findings"])
        assert inspect(data+extension(b"ABCD",b"A\x00B"))["status"]=="ok"
        print("sparse rebus keys, reversed chunk order, unbound/duplicate keys, unknown binary chunk checked")
        wrong = bytearray(data)
        wrong[-1] = 1
        assert inspect(bytes(wrong))["status"]=="invalid"
        wrong = bytearray(data)
        wrong[28:32] = b"3.0\0"
        assert inspect(bytes(wrong))["status"]=="unsupported"
        sample2 = Path("samples/corner-2.0.puz").read_bytes()
        wrong = sample2[:74]+b"\xff"+sample2[75:]
        assert any(f["code"]=="encoding" and f["offset"]==74 for f in inspect(wrong)["findings"])
        too_big = work/"large"
        with too_big.open("wb") as f:
            f.truncate(2*1024*1024+1)
        assert cli(too_big).returncode == 2
        assert cli(work/"missing").returncode == 2
        print("bad extension terminator, unknown version, UTF-8 error byte, oversize and missing inputs checked")
    print("verification passed")


if __name__ == "__main__":
    main()
