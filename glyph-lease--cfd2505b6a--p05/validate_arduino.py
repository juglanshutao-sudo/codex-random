"""Compile and execute the shipped sketch, then compare LCD bus writes with JSON."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

from glyph import load
from machine import EMPTY, replay
from validate import run

OFFICIAL = {
    "LiquidCrystal.cpp": "2913d012d4c7398324d690c7d94badfa3242eee829c060adcf8757e90c9d4834",
    "LiquidCrystal.h": "401df74a6b1fd297eb2a8af18ac838dcf201ffa5276c142261dae46eb446298b",
}

# Table of absolute addresses for the single-controller 20×4 fixture.
PORTS = (0x00, 0x40, 0x14, 0x54)
WINDOW = tuple(start+col for start in PORTS for col in range(20))
assert len(set(WINDOW)) == 80


def decode(lines, upstream):
    """Decode the driver's four-bit GPIO handshake and subsequent enable strobes."""
    if not upstream:
        return [(op, int(v)) for op, v in (line.split() for line in lines)]
    assert lines[:4] == ["N 0 3"]*3 + ["N 0 2"], lines[:4]
    result = []
    pending = None
    for line in lines[4:]:
        op, *values = line.split()
        if op == "T":
            assert pending is None
            result.append(("T", int(values[0])))
        else:
            assert op == "N"
            mode, nibble = map(int, values)
            if pending is None:
                pending = mode, nibble
            else:
                assert pending[0] == mode
                result.append(("D" if mode else "C", 16*pending[1]+nibble))
                pending = None
    assert pending is None
    return result


def expected_bus(ops):
    result = [("C", v) for v in (0x28, 0x0c, 1, 6)]
    for op in ops:
        if op[0] == "LOAD":
            result.append(("C", 0x40 | op[1]*8))
            result.extend(("D", v) for v in op[2])
        elif op[0] == "CELL":
            result.extend((("C", 0x80 | (PORTS[op[1]]+op[2])), ("D", op[3])))
        else:
            result.append(("T", op[1]))
    return result


def simulate(bus, snaps, ddram, cgram):
    address = 0
    mode = "unknown"
    cursor_blink = shifted = True
    increment = False
    cleared = display_on = False
    frame_index = 0
    cell_addresses = set()
    for command, n in bus:
        if command == "C":
            if n & 128:
                mode, address = "ddram", n & 127
            elif n & 64:
                mode, address = "cgram", n & 63
            elif n == 1:
                ddram[:] = [32]*128
                mode, address = "ddram", 0
                shifted, cleared = False, True
            elif n == 0x0c:
                cursor_blink, display_on = False, True
            elif n == 6:
                increment = True
            else:
                assert n == 0x28
        elif command == "D":
            assert cleared and increment and display_on and not (shifted or cursor_blink)
            if mode == "cgram":
                # A row write can become visible even *during* createChar.
                assert not any(ddram[a] == address//8 for a in WINDOW)
                cgram[address] = n
            else:
                assert mode == "ddram" and address in WINDOW
                cell_addresses.add(address)
                ddram[address] = n
            address += 1
        else:
            assert command == "T"
            codes = tuple(ddram[a] for a in WINDOW)
            pixels = tuple(EMPTY if code == 32 else tuple(cgram[8*code:8*code+8]) for code in codes)
            snap = snaps[frame_index]
            assert (n, codes, pixels) == (snap.ms, snap.codes, snap.pixels)
            frame_index += 1
    assert frame_index == len(snaps)
    for first in PORTS:
        assert {first, first+19} <= cell_addresses
    return len(cell_addresses)


def compile_run(root, temp, source, upstream=None):
    binary = temp / "sketch"
    library = upstream or root/"host/stub"
    args = ["g++", "-std=c++11", "-O2", "-Wall", "-Wextra",
            "-I", str(library), "-I", str(root/"host"), "-x", "c++", str(source), str(root/"host/runner.cpp")]
    if upstream:
        args.append(str(upstream/"LiquidCrystal.cpp"))
    subprocess.run([*args, "-o", str(binary)], check=True)
    output = subprocess.check_output([str(binary)], text=True)
    first, second = output.split("START\n")[1:]
    return [decode(block.splitlines(), bool(upstream)) for block in (first, second)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--liquidcrystal-src", type=Path, help="另用官方 1.0.7 src 目录实编译")
    parser.add_argument("--trace", type=Path, help="保存最后一组第一遍播放的总线字节")
    args = parser.parse_args()
    root = Path.cwd()
    backends = [("本地 API 桩", None)]
    if args.liquidcrystal_src:
        directory = args.liquidcrystal_src.resolve()
        for filename, digest in OFFICIAL.items():
            assert hashlib.sha256((directory/filename).read_bytes()).hexdigest() == digest, filename
        backends.append(("官方 LiquidCrystal 1.0.7 四位 GPIO", directory))
    print(subprocess.check_output(["g++", "--version"], text=True).splitlines()[0])
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        stream = temp/"panel.ops.json"
        run("compile", "examples/harbor20x4.json", "-o", stream)
        print(run("verify", "examples/harbor20x4.json", stream))
        run("arduino", stream, "--name", "harbor", "-o", temp/"Harbor.h")
        example = root/"examples/HarborPanel"
        assert (temp/"Harbor.h").read_bytes() == (example/"Harbor.h").read_bytes()
        sketch = temp/"HarborPanel.ino"
        shutil.copyfile(example/sketch.name, sketch)
        program = load(stream)
        snaps, hazards = replay(program)
        assert not hazards
        target = expected_bus(program["ops"])
        for label, directory in backends:
            runs = compile_run(root, temp, sketch, directory)
            ddram, cgram = [0]*128, [31]*64  # Deliberately dirty on entry.
            for bus in runs:
                assert bus == target
                count = simulate(bus, snaps, ddram, cgram)
            print(f"{label}：两次播放各 {len(bus)} 个总线/停留事件，逐条等于 JSON；"
                  f"写入 {count} 个不同 DDRAM 地址，逐帧码位/点阵/驻留全部一致。")
        if args.trace:
            args.trace.write_text("\n".join(f"{op} {v if op=='T' else format(v,'02X')}" for op,v in bus)+"\n")
        print("四行两端：00–13 / 40–53 / 14–27 / 54–67；停留 190、460、670 ms。")
        print("每个 CGRAM 行字节写入时均无旧引用；脏屏起播及原地再次播放均通过。")


if __name__ == "__main__":
    main()
