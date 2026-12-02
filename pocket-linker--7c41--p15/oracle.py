"""Black-box differential check. Uses JSON input, the public CLI and a byte-address dictionary."""
import hashlib
import itertools
import json
import random
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FORMATS = {"ABS8": "B", "ABS16": "H", "ABS32": "I", "PC8": "b", "PC16": "h", "PC32": "i"}


def expected(objects, base):
    groups = list(dict.fromkeys(s["name"] for obj in objects for s in obj["sections"]))
    addr = base
    mem = {}
    starts = {}
    placements = []
    for group, obj in itertools.product(groups, objects):
        for sec in obj["sections"]:
            if sec["name"] != group:
                continue
            before = addr
            while addr % sec.get("align", 1):
                mem[addr] = 0
                addr += 1
            starts[obj["object"], group] = addr
            raw = bytes.fromhex(sec["hex"])
            placements.append((obj["object"], group, addr, addr - before, len(raw)))
            for byte in raw:
                mem[addr] = byte
                addr += 1
    slots = []
    for obj in objects:
        for rel in obj.get("relocations", []):
            # Resolve each reference by scanning all candidates in precedence order.
            # First equal-precedence candidate wins by the given object's position.
            matches = []
            for owner in objects:
                for sym in owner.get("symbols", []):
                    if sym["name"] != rel["symbol"]:
                        continue
                    if sym["binding"] == "local" and owner is not obj:
                        continue
                    rank = ["local", "strong", "weak"].index(sym["binding"])
                    symbol_addr = starts[owner["object"], sym["section"]] + sym["offset"]
                    matches.append((rank, owner["object"], symbol_addr))
            _, winner, symbol = min(matches, key=lambda row: row[0])
            place = starts[obj["object"], rel["section"]] + rel["offset"]
            add = rel.get("addend", 0)
            value = symbol + add
            if rel["type"].startswith("PC"):
                value -= place
            field = struct.pack("<" + FORMATS[rel["type"]], value)
            before = bytes(mem[i] for i in range(place, place + len(field)))
            slots.append((winner, symbol, add, place, value, before.hex(), field.hex()))
            for i, byte in enumerate(field):
                mem[place + i] = byte
    return bytes(mem[i] for i in range(base,addr)), placements, slots


def sample(rng):
    objects = []
    for i, name in enumerate(("router", "first", "second")):
        # All objects define the same private label. One of two weak exports can
        # also be replaced by a strong definition in a later/earlier input.
        text = {"name": ".text", "hex": rng.randbytes(24 + rng.randrange(3)).hex(), "align": rng.choice([1,2,4,8])}
        data = {"name": ".data", "hex": rng.randbytes(3 + rng.randrange(3)).hex(), "align": rng.choice([1,2,4])}
        sections = [text, data]
        rng.shuffle(sections)
        syms = [{"name": "home", "section": ".text", "offset": 3+i, "binding": "local"},
                {"name": f"export{i}", "section": ".data", "offset": 1, "binding": "strong"}]
        if i != 0:
            syms.append({"name":"hook","section":".data","offset":0,
                         "binding":"strong" if i == 2 and rng.randrange(2) else "weak"})
        rels = []
        for offset, mode, symbol in [(0,"ABS8","hook"),(2,"PC8","home"),
                                     (4,"ABS16",f"export{(i+1)%3}"),(8,"PC16","hook"),
                                     (12,"ABS32","home"),(18,"PC32",f"export{(i+2)%3}")]:
            rels.append({"section":".text","offset":offset,"type":mode,"symbol":symbol,
                         "addend":rng.randrange(0,7)})
        rng.shuffle(rels)
        objects.append({"object":name,"sections":sections,"symbols":syms,"relocations":rels})
    rng.shuffle(objects)
    return objects


def check(folder, objects, base):
    inputs = []
    for i, obj in enumerate(objects):
        path = folder / f"input-{i}.json"
        path.write_text(json.dumps(obj))
        inputs.append(path)
    out = folder / "out.zip"
    subprocess.run([sys.executable,"-B",ROOT/"linker.py","--base",str(base),"-o",out,*inputs],
                   check=True,stdout=subprocess.DEVNULL)
    expected_bytes, placements, slots = expected(objects, base)
    with zipfile.ZipFile(out) as z:
        assert z.namelist() == ["image.bin", "map.json"]
        image = z.read("image.bin")
        table = json.loads(z.read("map.json"))
    assert image == expected_bytes
    assert table["sha256"] == hashlib.sha256(image).hexdigest()
    assert table["size"] == len(image) and table["base"] == base
    assert [(s["object"],s["section"],s["address"],s["padding_before"],s["size"])
            for s in table["sections"]] == placements
    assert [(r["bound_object"],r["S"],r["A"],r["P"],r["value"],r["before"],r["written"])
            for r in table["patches"]] == slots
    return len(slots), len(placements)


def main():
    rng = random.Random(0x7C4115)
    patches = sections = 0
    with tempfile.TemporaryDirectory() as tmp:
        for _ in range(64):
            count, n = check(Path(tmp), sample(rng), rng.randrange(1,51))
            patches += count
            sections += n
    print("Seed 0x7c4115: 64 separately generated CLI links")
    print(f"{sections} section placements, {patches} relocations; six encodings")
    print("All images, hashes, section addresses, padding, and S/A/P traces matched the independent oracle.")


if __name__ == "__main__":
    main()
