"""Run core checks with Python 3 and Node.js; --browser adds real UI tests."""
import argparse
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--browser',action='store_true')
    args=p.parse_args()
    probe=subprocess.check_output([sys.executable,'-B',str(ROOT/'evidence/v0/probe.py')],text=True)
    assert probe==(ROOT/'evidence/v0/observed.txt').read_text()
    print(probe,end='',flush=True)
    subprocess.run(['node',str(ROOT/'test.js')],check=True)
    if args.browser:
        subprocess.run([sys.executable,'-B',str(ROOT/'evidence/ui/check.py')],check=True)
if __name__=='__main__':main()
