"""Reopen the exported SMF subset and print pitch at each note-on and its length."""
import argparse
from io import BytesIO
import struct


def read_exact(stream, n):
    data = stream.read(n)
    if len(data) != n:
        raise ValueError("truncated MIDI")
    return data


def read_length(stream):
    value = 0
    for _ in range(4):
        b = read_exact(stream, 1)[0]
        value = value * 128 + b % 128
        if b < 128:
            return value
    raise ValueError("invalid variable-length value")


def decode(data):
    stream = BytesIO(data)
    if read_exact(stream, 4) != b"MThd":
        raise ValueError("missing MIDI header")
    header_len, fmt, tracks, division = struct.unpack(">IHHH", read_exact(stream, 10))
    if (header_len, fmt, tracks, division) != (6, 1, 5, 480):
        raise ValueError("expected conductor plus four tracks at 480 PPQN")
    parts, tempos = [], []
    for track in range(tracks):
        if read_exact(stream, 4) != b"MTrk":
            raise ValueError("missing track")
        payload = BytesIO(read_exact(stream, int.from_bytes(read_exact(stream, 4))))
        name, notes, active, tick = "", [], None, 0
        while True:
            tick += read_length(payload)
            status = read_exact(payload, 1)[0]
            if status == 255:
                kind = read_exact(payload, 1)[0]
                body = read_exact(payload, read_length(payload))
                if kind == 3:
                    name = body.decode()
                if kind == 81:
                    tempos.append(int.from_bytes(body))
                if kind == 47:
                    if body or payload.read() or active is not None:
                        raise ValueError("invalid track ending")
                    break
            elif status == 192 + track - 1:
                read_exact(payload, 1)
            elif status in (144 + track - 1, 128 + track - 1):
                pitch, velocity = read_exact(payload, 2)
                if status >> 4 == 9 and velocity:
                    if active is not None:
                        raise ValueError("overlapping notes")
                    active = (tick, pitch)
                else:
                    if active is None or active[1] != pitch:
                        raise ValueError("unmatched note off")
                    notes.append((active[0], pitch, tick-active[0]))
                    active = None
            else:
                raise ValueError(f"unexpected status 0x{status:02x}")
        if track:
            parts.append((name, notes))
    if stream.read() or len(tempos) != 1:
        raise ValueError("unexpected data or tempo count")
    return tempos[0], parts


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("midi", type=argparse.FileType("rb"))
    speed, parts = decode(cli.parse_args().midi.read())
    print("tempo_us", speed, "division", 480)
    for voice, notes in parts:
        print(voice, notes)
