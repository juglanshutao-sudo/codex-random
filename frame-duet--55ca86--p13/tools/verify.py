"""Replay independent format oracles, bounded partitions, diagnostic and CLI checks."""
from pathlib import Path
import hashlib
import itertools
import json
import random
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from schema import SchemaError, compile_schema, generate, load_json, unique
from duet import compare
from wire_runtime import Decoder, WireError, encode_record

SCHEMA = load_json(ROOT / "examples/score-v1.json")
IR, _ = compile_schema(SCHEMA)
NEW = compile_schema(load_json(ROOT / "examples/score-v2.json"))[0]


def oracle(raw):
    """Independent sequential reader for the single Pocket Score v1 grammar."""
    at = 0
    def take(n):
        nonlocal at
        if at + n > len(raw):
            raise ValueError("short")
        v = raw[at:at+n]
        at += n
        return v
    out = []
    while at < len(raw):
        start = at
        spans = []
        def span(path, left):
            spans.append(dict(path=path, start=left, end=at))
        tag = take(1)[0]
        span("$.kind", start)
        b = at
        body = {}
        if tag == 1:
            n = take(1)[0]
            if n > 48:
                raise ValueError("overlong")
            span("$.body.size", b)
            left = at
            body = {"size": n, "title": take(n).hex()}
            span("$.body.title", left)
        elif tag == 2:
            n = take(1)[0]
            if n > 32:
                raise ValueError("overlong")
            span("$.body.count", b)
            left = at
            notes = []
            for i in range(n):
                note = {}
                for name, width in (("delta", 2), ("pitch", 1), ("velocity", 1)):
                    begin = at
                    v = struct.unpack(">H" if width == 2 else "B", take(width))[0]
                    if width == 1 and v > 127:
                        raise ValueError("note out of range")
                    note[name] = v
                    span(f"$.body.notes[{i}].{name}", begin)
                notes.append(note)
            span("$.body.notes", left)
            body = {"count": n, "notes": notes}
        elif tag != 0:
            raise ValueError("unsupported")
        span("$.body", b)
        left = at
        vendor = take(1).hex()
        span("$.vendor", left)
        out.append(dict(start=start, end=at, spans=spans, value=dict(kind=tag,body=body,vendor=vendor)))
    return out


def partitions(raw):
    for mask in range(1 << (len(raw)-1)):
        points = [0]+[i for i in range(1,len(raw)) if mask & 1 << (i-1)]+[len(raw)]
        yield [raw[a:b] for a,b in zip(points,points[1:])]


def read(parts, ir=IR):
    d = Decoder(ir)
    frames = []
    for p in parts:
        frames.extend(d.feed(p))
    d.finish()
    return frames


def rejected(fn, exc=ValueError):
    try:
        fn()
    except exc as error:
        return error
    raise AssertionError("expected rejection")


def main():
    results = {}
    fixtures = [bytes.fromhex(h) for h in ("00ff","0100aa","0103526564e7","0200a5","020101807f00a5")]
    total = 0
    for raw in fixtures:
        expected = oracle(raw)
        for cuts in partitions(raw):
            assert read([b"",*cuts,b""]) == expected
            total += 1
        assert encode_record(IR,expected[0]["value"]) == raw
    results["all_nonempty_partitions"] = {"hex":[r.hex() for r in fixtures],"schedules":total}

    golden = (ROOT / "examples/pocket.score").read_bytes()
    assert b"".join(encode_record(IR, v) for v in load_json(ROOT/"examples/score-values.json")) == golden
    rng = random.Random(631936)
    records = []
    for i in range(250):
        tag = rng.randrange(3)
        if tag == 0:
            body = b""
        elif tag == 1:
            n = rng.randrange(49)
            body = bytes([n]) + bytes(rng.randrange(256) for _ in range(n))
        else:
            n = rng.randrange(33)
            body = bytes([n]) + b"".join(struct.pack(">HBB",rng.randrange(65536),rng.randrange(128),rng.randrange(128)) for _ in range(n))
        records.append(bytes([tag])+body+bytes([rng.randrange(256)]))
    wire = b"".join(records)
    expected = oracle(wire)
    for _ in range(20):
        chunks, i = [], 0
        while i<len(wire):
            j = i+rng.randint(1,64)
            chunks.append(wire[i:j])
            i=j
        assert read(chunks) == expected
    assert b"".join(encode_record(IR, v["value"]) for v in expected) == wire
    results["random_stream"] = dict(seed=631936, records=len(records), bytes=len(wire), schedules=20,
                                    sha256=hashlib.sha256(wire).hexdigest())
    for n in range(1,len(fixtures[-1])):
        e = rejected(lambda: read([fixtures[-1][:n]]), WireError)
        assert e.diagnostic["offset"] == n and e.diagnostic["code"] == "truncated"
    failures = {}
    for h, code, path, pos in (("03","unknown-tag","$.body",1),("0131","limit","$.body.title",2),
                               ("0221","limit","$.body.notes",2),("0201000080","range","$.body.notes[0].pitch",4)):
        for cuts in partitions(bytes.fromhex(h)):
            e = rejected(lambda: read(cuts), WireError)
            assert (e.diagnostic["code"],e.diagnostic["path"],e.diagnostic["offset"]) == (code,path,pos)
        failures[h] = [code,path,pos]
    d = Decoder(IR)
    e = rejected(lambda: d.feed(bytes.fromhex("00ff03")), WireError)
    assert e.completed == oracle(bytes.fromhex("00ff"))
    rejected(lambda: d.feed(b""))
    assert read([]) == []
    results["malformed_examples"] = failures
    values = [f["value"] for f in oracle(golden)]
    values[0]["body"]["title"] = b"Celesta".hex()
    values[1]["body"]["notes"].pop()
    changed = b"".join(encode_record(IR, v) for v in values)
    check = oracle(changed)
    assert check[0]["value"]["body"]["size"]==7 and check[1]["value"]["body"]["count"]==2
    assert [f["value"]["vendor"] for f in check]==["e7","a5","80"]
    results["edit"] = dict(before=golden.hex(), after=changed.hex())
    result = compare(IR,NEW,[0,1,2],8,50)
    assert result["hex"]=="0000" and result["tested"]==5
    for n in (0,1):
        for candidate in itertools.product(range(256), repeat=n):
            try:
                valid = len(oracle(bytes(candidate))) == 1
            except ValueError:
                valid = False
            assert not valid
    assert compare(NEW, IR, [0,1,2], 4, 121)["status"]=="exhausted-within-bound"
    assert compare(IR, NEW,[0,1,2],8,4)["status"]=="incomplete"
    results["shorter_candidates_independent_full_alphabet"] = 257

    def f(name, typ, **kw):
        return dict(name=name,type=typ,**kw)
    cases = [
        [], [f("x","bytes",size="n",limit=4),f("n","u8")],
        [f("x","u8"),f("x","u16be")],
        [f("n","u8"),f("x","bytes",size="n",limit=4),f("y","bytes",size="n",limit=4)],
        [f("n","u8"),f("v","switch",on="n",cases={"01":[]})],
        [f("n","u8"),f("v","switch",on="n",cases={"1":[f("v","bytes",size="n",limit=4)]})],
        [f("x","array",count=65536,fields=[])], [f("x","bytes",size=1048577)],
        [f("x","u8",max=-1)], [f("x","u8",typo=1)], [f("a","u8",min=5),f("b","bytes",size="a",limit=4)]]
    for case in cases:
        rejected(lambda: compile_schema({"name":"bad","fields":case}), SchemaError)
    rejected(lambda: json.loads('{"0":[],"0":[]}',object_pairs_hook=unique),SchemaError)
    results["rejected_schemas"] = len(cases)+1
    for v in ({"kind":3,"body":{},"vendor":"01"}, {"kind":0,"body":{"x":1},"vendor":"01"},
              {"kind":1,"body":{"title":"a"},"vendor":"01"}, {"kind":0,"body":{},"vendor":"0102"}):
        rejected(lambda: encode_record(IR,v))
    tim = (ROOT/"data/presets.phdr").read_bytes()
    sf = compile_schema(load_json(ROOT/"examples/sf2-phdr.json"))[0]
    rows = read([bytes([b]) for b in tim], sf)
    names=[]
    for i,(record, frame) in enumerate(zip(struct.iter_unpack("<20sHHHIII",tim),rows)):
        v = frame["value"]
        names.append(record[0].split(b"\0")[0].decode("ascii"))
        assert (bytes.fromhex(v["preset_name"]),v["preset"],v["bank"],v["bag_index"],v["library"],v["genre"],v["morphology"]) == record
        assert (frame["start"],frame["end"]) == (38*i,38*i+38)
    assert len(rows)==8 and b"".join(encode_record(sf,fr["value"]) for fr in rows)==tim
    results["TimGM6mb_preset_names"] = names
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"standalone.py"
        generate(SCHEMA,path)
        assert path.read_bytes()==(ROOT/"generated/score_v1.py").read_bytes()
        generate(load_json(ROOT/"examples/score-v2.json"),Path(tmp)/"v2.py")
        assert (Path(tmp)/"v2.py").read_bytes()==(ROOT/"generated/score_v2.py").read_bytes()
        code = ("import runpy; m=runpy.run_path('standalone.py'); "
                "raw=bytes.fromhex('00ff'); d=m['decoder'](); f=d.feed(raw); "
                "d.finish(); assert m['encode'](f[0]['value'])==raw")
        subprocess.run([sys.executable,"-I","-c",code],cwd=tmp,check=True)
        cli = [sys.executable,str(ROOT/"duet.py")]
        def run(*args, expect=0):
            p = subprocess.run([*cli,*map(str,args)],capture_output=True,cwd=tmp)
            assert p.returncode==expect,(p.returncode,p.stderr,p.stdout)
            return json.loads(p.stdout if p.stdout else p.stderr)
        schema = ROOT/"examples/score-v1.json"
        example = ROOT/"examples/pocket.score"
        editable = run("inspect",schema,example,"--chunk",1,"--values")
        (Path(tmp)/"v.json").write_text(json.dumps(editable))
        run("encode",schema,"v.json","rebuilt.score")
        assert (Path(tmp)/"rebuilt.score").read_bytes()==golden
        (Path(tmp)/"bad.score").write_bytes(golden[:-1])
        assert run("inspect",schema,"bad.score",expect=1)["code"]=="truncated"
        assert run("compare",schema,schema,"--alphabet","0001","--max-bytes","8","--budget","3",expect=2)["status"]=="incomplete"
    results["standalone_and_cli"] = "both generated modules reproducible; isolated import and CLI roundtrip passed"
    print(json.dumps(results, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
