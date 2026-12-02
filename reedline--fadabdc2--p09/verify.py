"""Run the rules, independent study oracle and real browser acceptance."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
for command in (['node','verify.cjs'],['node','spike.cjs'],['node','record-check.cjs'],
                [sys.executable,'-B','oracle.py'],[sys.executable,'-B','browser_check.py']):
    subprocess.run(command,cwd=root,check=True)
