"""Re-run the original demonstration tests and remove machine-specific paths."""
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
dest = Path(sys.argv[1]) if len(sys.argv) == 2 else here.parent
dest.mkdir(parents=True, exist_ok=True)
for wave in range(1, 4):
    result = subprocess.run(
        ["node", "--test", "--test-isolation=none", "--test-reporter=junit", "ledger.test.cjs"],
        env={**os.environ, "QUARRY_WAVE": str(wave)}, cwd=here, capture_output=True)
    if result.returncode != 1:
        raise RuntimeError(f"Unexpected demo exit {result.returncode}: {result.stderr!r}")
    root = ET.fromstring(result.stdout.decode().replace(str(here) + "/", ""))
    cases = list(root.iter("testcase"))
    if len(cases) != (4 if wave == 2 else 5):
        raise RuntimeError(f"Node reporter did not emit all cases for wave {wave}")
    for suite in root.iter("testsuite"):
        suite.attrib.pop("hostname", None)
    ET.ElementTree(root).write(dest / f"wave-{wave}.xml", encoding="utf-8", xml_declaration=True)
    print(f"wave-{wave}: Node exit {result.returncode}, {len(cases)} cases")
