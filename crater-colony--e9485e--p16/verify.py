"""Run deterministic core and original V0 verification; --browser adds actual Chromium flows."""
from pathlib import Path
import argparse,sys,subprocess,json,struct
root=Path(__file__).resolve().parent
def main():
    args=argparse.ArgumentParser(description=__doc__);args.add_argument('--browser',action='store_true')
    opts=args.parse_args()
    def output(*cmd):return subprocess.check_output(cmd,cwd=root,text=True)
    probe=output(sys.executable,'-B','evidence/v0/probe.py')
    assert probe==(root/'evidence/v0/output.txt').read_text()
    print(probe,end='')
    checks=output('node','check.js')
    assert checks==(root/'evidence/checks.txt').read_text()
    print(checks,end='')
    for name,size in [('desktop',(1280,880)),('mobile',(390,844))]:
        for suffix in ['', '-reply']:
            data=(root/'evidence/ui'/f'{name}{suffix}.png').read_bytes()
            assert data[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',data[16:24])==size
    for rel in json.loads((root/'project.json').read_text())['evidence']:assert (root/rel).is_file(),rel
    if opts.browser:subprocess.run([sys.executable,'-B','evidence/browser.py'],cwd=root,check=True)
if __name__=='__main__':main()
