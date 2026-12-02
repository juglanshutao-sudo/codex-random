"""Capture raw press/release times from a mouse acting as a straight key."""
import os
import re
import sys
import time

from keyhand import MAX_EVENTS, validate_record


def capture(record_id):
    if os.name != "posix" or not (sys.stdin.isatty() and sys.stderr.isatty()):
        raise ValueError("record needs a POSIX mouse-reporting terminal; use import-edges for a CSV logger")
    import termios
    import tty
    fd = sys.stdin.fileno()
    original = termios.tcgetattr(fd)
    times = []
    packet = bytearray()
    control = sys.stderr
    try:
        tty.setcbreak(fd)
        control.write("\x1b[?1000h\x1b[?1006hHold the left mouse button for each mark. Press Enter after the last release.\n")
        control.flush()
        while True:
            c = os.read(fd, 1)
            if not c:
                raise ValueError("terminal disconnected")
            if c in (b"\n", b"\r"):
                break
            if c == b"\x1b":
                packet = bytearray(c)
            elif packet:
                packet.extend(c)
                if len(packet) > 40:
                    packet.clear()
                elif c in (b"M", b"m"):
                    event = re.fullmatch(rb"\x1b\[<0;\d+;\d+([Mm])", bytes(packet))
                    packet.clear()
                    if not event:
                        continue
                    if (event[1] == b"M") != (len(times) % 2 == 0):
                        raise ValueError("unpaired mouse edge; record the phrase again")
                    if len(times) >= MAX_EVENTS + 1:
                        raise ValueError("phrase exceeds recording limit")
                    times.append(time.monotonic_ns())
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, original)
        control.write("\x1b[?1006l\x1b[?1000l")
        control.flush()
    if not times or len(times) % 2:
        raise ValueError("capture needs complete press/release pairs")
    record = {"id": record_id, "source": {"kind": "terminal_mouse", "clock": "monotonic_ns"},
              "ms": [(b-a)/1e6 for a,b in zip(times, times[1:])]}
    validate_record(record, labelled=False)
    return record
