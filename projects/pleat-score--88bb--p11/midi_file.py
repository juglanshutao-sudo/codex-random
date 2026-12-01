"""Standard MIDI file type 0; markers carry tablature into a sequencer."""
import struct


def vlq(n):
    data = [n & 127]
    while n > 127:
        n >>= 7
        data.append((n & 127) | 128)
    return bytes(reversed(data))


def meta(kind, value):
    return bytes((0xff, kind)) + vlq(len(value)) + value


def midi(report):
    # Tick division is chosen per file so every exercise tick is exact.
    track = bytearray()
    last_at = 0

    def put(at, event):
        nonlocal last_at
        track.extend(vlq((at-last_at)*24) + event)
        last_at = at

    put(0,meta(3,report["title"].encode("utf-8")))
    put(0,meta(0x51,round(60_000_000/report["tempo"]).to_bytes(3,"big")))
    put(0,bytes((0xc0,21)))  # GM program 22 (zero-based 21), accordion
    phrase = None
    air = report["start_air"]
    for event in report["events"]:
        at = event["tick"]
        if event["phrase"] != phrase:
            phrase = event["phrase"]
            marker = f"{phrase}. {event['phrase_name']} | start air {air}/{report['capacity']}"
            put(at,meta(6,marker.encode("utf-8")))
        air = event["air"]
        if event["pitch"] is not None:
            text = f"{event['direction']} {event['row']}/{event['button']}"
            put(at,meta(5,text.encode("utf-8")))
            put(at,bytes((0x90,event["pitch"],92)))
            put(at+event["ticks"],bytes((0x80,event["pitch"],0)))
    put(report["total_ticks"],meta(0x2f,b""))
    header = b"MThd" + struct.pack(">IHHH",6,0,1,24*report["ticks_per_beat"])
    return header + b"MTrk" + struct.pack(">I",len(track)) + bytes(track)
