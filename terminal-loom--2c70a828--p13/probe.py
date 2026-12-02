"""Capture real ncurses behavior before fixing the VM's semantic contract."""
import curses
import json
import subprocess

TERM = "xterm-256color"


def probe():
    curses.setupterm(TERM, 1)
    rows = []
    for capability, cases in {
        "setaf": [[0], [7], [8], [15], [16], [255]],
        "setab": [[7], [8], [15], [16]],
        "cup": [[0, 0], [23, 79], [99, 149]],
    }.items():
        raw = curses.tigetstr(capability)
        for args in cases:
            result = subprocess.check_output(["tput", "-T", TERM, capability, *map(str, args)])
            rows.append(dict(name=capability, args=args, program=raw.hex(), tput=result.hex()))
    return {"terminal": TERM, "version": subprocess.check_output(["tput", "-V"], text=True).strip(),
            "cases": rows}


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
