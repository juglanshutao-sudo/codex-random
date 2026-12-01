"""V0: test the publication boundary with a real child-process exit."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    for number in [1, 2]:
        generation = work / str(number)
        generation.mkdir()
        (generation / "asset").write_text(str(number))
        (generation / "ledger").write_text(str(number))
    (work / "current").symlink_to("1")
    proc = subprocess.run([sys.executable, "-c",
        "import os; os.symlink('2','candidate'); os._exit(19)"], cwd=work)
    assert proc.returncode == 19
    assert [(work / "current" / name).read_text() for name in ("asset", "ledger")] == ["1", "1"]
    os.replace(work / "candidate", work / "current")
    assert [(work / "current" / name).read_text() for name in ("asset", "ledger")] == ["2", "2"]
    print("child exit 19 before replace: asset=1 ledger=1")
    print("after retry and replace: asset=2 ledger=2")
