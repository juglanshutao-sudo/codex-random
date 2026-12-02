"""Parse generated SMF events independently of the writer."""
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from verify_cli import ROOT, run


def varint(stream):
    n = 0
    for b in stream:
        n = n*128 + (b & 127)
        if b < 128:
            return n
    raise ValueError("unterminated variable integer")


def read_file(path):
    data = path.read_bytes()
    magic, header, fmt, tracks, ppq, chunk, length = struct.unpack(">4sIHHH4sI",data[:22])
    assert (magic,header,fmt,tracks,chunk,length) == (b"MThd",6,0,1,b"MTrk",len(data)-22)
    stream = iter(data[22:])
    events = []
    at = 0
    while True:
        at += varint(stream)
        op = next(stream)
        if op == 255:
            kind = next(stream)
            val = bytes(next(stream) for _ in range(varint(stream)))
            events.append((at,kind,val))
            if kind == 47:
                break
        else:
            value = bytes(next(stream) for _ in range(1 if op==192 else 2))
            events.append((at,op,value))
    assert list(stream) == []
    return ppq,events


class Midi(TestCase):
    def test_partial_rehearsal(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"phrase.mid"
            opts = [ROOT/"examples/quay-waltz.json","--phrase","2","--tempo","60"]
            report = json.loads(run(*opts,"--format","json").stdout)
            self.assertEqual((report["start_air"],report["source_tick"],report["total_ticks"]),(7,12,12))
            self.assertEqual(report["events"][0]["event"],7)
            proc = run(*opts,"--format","midi","-o",p)
            self.assertEqual(proc.returncode,0,proc.stderr)
            ppq,events = read_file(p)
            self.assertEqual(ppq,48)
            self.assertIn((0,81,(1_000_000).to_bytes(3,"big")),events)
            self.assertIn((0,6,b"2. Lean into the C | start air 7/14"),events)
            notes = [e for e in report["events"] if e["pitch"] is not None]
            for at,op,val in events:
                if op == 144:
                    note = notes.pop(0)
                    self.assertEqual((at,val[0]),(note["tick"]*24,note["pitch"]))
                    self.assertIn(((note["tick"]+note["ticks"])*24,128,bytes((val[0],0))),events)
            self.assertFalse(notes)
            self.assertEqual(events[-1],(288,47,b""))  # includes trailing rest

    def test_failure_preserves_existing_midi(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"drill.mid"
            path.write_bytes(b"old")
            p = run(ROOT/"examples/air-limit.json","--format","midi","-o",path)
            self.assertEqual(p.returncode,1)
            self.assertEqual(path.read_bytes(),b"old")

    def test_repair_witness(self):
        report = json.loads(run(ROOT/"examples/locked-turn.json","--format","json").stdout)
        self.assertEqual(report["candidate"]["violations"],["reversals"])
        self.assertEqual(report["candidate"]["turns_needed"],1)
        self.assertEqual(report["candidate"]["turns_allowed"],0)
        self.assertEqual(report["phrase_event"],3)


if __name__ == "__main__":
    main()
