"""Record the end-to-end cost of independent Python processes on Unix."""
import json
import os
import platform
import resource
import subprocess
import sys
import time
from pathlib import Path

from model import BASE, DEFAULT_MODEL


def main():
    calls = {"train_in_memory": "from model import rows, train; train(rows())",
             "inspect": "from model import load; from verdict import analyze; from pathlib import Path; analyze(Path('examples/archive-note.bin').read_bytes(), load())",
             "inspect_65520_bytes": "from model import load; from verdict import analyze; from pathlib import Path; s=Path('examples/archive-note.bin').read_bytes()+b' '; analyze(s*1872, load())",
             "holdout": "from evaluate import evaluate; evaluate('test')"}
    out = {"python": platform.python_version(), "machine": platform.machine(),
           "system": platform.system(), "artifact_bytes": DEFAULT_MODEL.stat().st_size, "operations": {}}
    for label, stmt in calls.items():
        start = time.monotonic()
        p = subprocess.Popen([sys.executable, "-c", stmt], cwd=BASE)
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        if p.returncode:
            raise SystemExit(p.returncode)
        out["operations"][label] = {"seconds": round(time.monotonic() - start, 4),
                                    "max_rss_platform_units": usage.ru_maxrss}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
