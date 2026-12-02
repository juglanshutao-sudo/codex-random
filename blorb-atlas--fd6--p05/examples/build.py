"""Build the original Tide Bell story, artwork, sound and two release packages."""
import argparse
from math import exp, pi, sin
from pathlib import Path
import struct
import zlib


def u32(n):
    return struct.pack(">I", n)


def chunk(kind, data):
    return kind + u32(len(data)) + data + bytes(len(data) % 2)


def png_block(kind, raw):
    return u32(len(raw)) + kind + raw + u32(zlib.crc32(kind + raw))


def cover():
    # A lighthouse on a breakwater, in four colours. RGB rows, PNG filter zero.
    sea, sky, pale, light = [(24, 63, 78), (11, 26, 43), (206, 222, 205), (248, 183, 80)]
    rows = bytearray()
    for y in range(48):
        rows.append(0)
        for x in range(48):
            color = sea if y > 29 else sky
            if (x * 29 + 7 * y) % 79 == 3 and y < 18:
                color = pale
            if 15 <= y < 20 and x > 24 and (x - 24) > abs(y - 17) * 5:
                color = light
            if 21 <= x <= 26 and 16 <= y <= 35:
                color = light if y < 19 else pale
            if y in (15, 19, 25) and 20 <= x <= 27 or (y >= 34 + abs(x - 24) // 4):
                color = sky
            rows.extend(color)
    ihdr = struct.pack(">2I5B", 48, 48, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + png_block(b"IHDR", ihdr) + png_block(b"IDAT", zlib.compress(rows, 9)) + png_block(b"IEND", b"")


def bell():
    rate, frames = 8000, 2800
    samples = bytearray()
    for n in range(frames):
        t = n / rate
        wave = exp(-12 * t) * (0.58 * sin(2 * pi * 430 * t) + 0.23 * sin(2 * pi * 1118 * t))
        samples.extend(struct.pack(">h", round(wave * 32767)))
    # 8000 as an IEEE 80-bit extended integer.
    comm = struct.pack(">HIH", 1, frames, 16) + bytes.fromhex("400bfa00000000000000")
    return b"AIFF" + chunk(b"COMM", comm) + chunk(b"SSND", bytes(8) + samples)


def ztext(phrase):
    chars = [0 if c == " " else ord(c) - ord("a") + 6 for c in phrase]
    if not all(c == " " or "a" <= c <= "z" for c in phrase):
        raise ValueError("This story assembler supports lower-case letters and spaces")
    chars += [5] * (-len(chars) % 3)
    words = [(a << 10) | (b << 5) | c for a, b, c in zip(chars[::3], chars[1::3], chars[2::3])]
    words[-1] |= 0x8000
    return struct.pack(f">{len(words)}H", *words)


def say(phrase):
    return b"\xb2" + ztext(phrase) + b"\xbb"  # @print inline string; @new_line


def story():
    # V5 high memory at 0x400, initial PC directly addresses the first opcode.
    data = bytearray(1024)
    data[0] = 5
    for at, word in {2: 1, 4: 1024, 6: 1024, 8: 960, 10: 80, 12: 256, 14: 768, 24: 768}.items():
        struct.pack_into(">H", data, at, word)
    data[17] = 0x80  # Flags 2 bit 7: this story requests sound effects.
    data[18:24] = b"261202"
    data[960:964] = b"\x00\x06\x00\x00"  # Empty dictionary.
    struct.pack_into(">H", data, 80 + 126 + 12, 220)  # Empty property table of object 1.
    data.extend(say("the tide bell") + say("a lamp drifts past the last pier"))
    data.extend(say("press s to sound the bell or any other key to wait"))
    data.extend(bytes.fromhex("f6 7f 01 10"))  # @read_char 1 -> global 0
    wait_path = say("one lamp fades into the mist") + b"\xba"
    data.extend(bytes.fromhex("41 10 73"))  # @je global0 's' ?ring
    data.extend(struct.pack(">H", 0x8000 | (len(wait_path) + 2)))
    data.extend(wait_path)
    data.extend(bytes.fromhex("0f 00 08 11"))  # Read capability flags word after interpreter startup.
    data.extend(bytes.fromhex("47 11 80 47"))  # Skip sound when the interpreter clears bit 7.
    data.extend(bytes.fromhex("f5 57 03 02 08"))  # @sound_effect 3 2 8
    data.extend(say("three boats turn toward the light") + b"\xba")  # @quit
    data.extend(bytes(-len(data) % 4))
    struct.pack_into(">H", data, 26, len(data) // 4)
    struct.pack_into(">H", data, 28, sum(data[64:]) % 65536)
    return bytes(data)


def package():
    parts = [(b"ANNO", b"Tide Bell"), (b"ZCOD", story()), (b"Rect", struct.pack(">II", 48, 48)),
             (b"PNG ", cover()), (b"FORM", bell()), (b"TEXT", b"Pier register\nThree boats due.\n"),
             (b"Fspc", u32(7))]
    keys = [(b"Exec", 0, 1), (b"Pict", 3, 2), (b"Pict", 9, 2),
            (b"Pict", 7, 3), (b"Snd ", 3, 4), (b"Data", 1, 5)]
    pos = 24 + len(keys) * 12
    offsets = []
    chunks = []
    for kind, data in parts:
        offsets.append(pos)
        raw = chunk(kind, data)
        chunks.append(raw)
        pos += len(raw)
    records = b"".join(struct.pack(">4sII", kind, num, offsets[i]) for kind, num, i in keys)
    body = b"IFRS" + chunk(b"RIdx", u32(len(keys)) + records) + b"".join(chunks)
    original = b"FORM" + u32(len(body)) + body
    broken = bytearray(original)
    struct.pack_into(">I", broken, 24 + 4 * 12 + 8, offsets[4] + 8)
    return original, bytes(broken)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent)
    folder = parser.parse_args().out
    folder.mkdir(parents=True, exist_ok=True)
    clean, broken = package()
    for name, blob in [("tide-bell.zblorb", clean), ("misbound.zblorb", broken)]:
        (folder / name).write_bytes(blob)
        print(name, len(blob))
