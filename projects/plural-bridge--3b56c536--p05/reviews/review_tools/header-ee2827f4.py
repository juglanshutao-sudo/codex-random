from pathlib import Path
import sys,tempfile,subprocess,shlex
with tempfile.TemporaryDirectory() as d:
    t=Path(d); source=t/'header-fuzzy.po'; source.write_text('#, fuzzy\n\n'+Path('samples/source.po').read_text())
    cmd=[sys.executable,'-B','bridge.py',str(source),'--out',str(t/'out'),'--rule','nplurals=2; plural=n==1;']
    p=subprocess.run(cmd,capture_output=True,text=True); print('$',shlex.join(cmd),'exit',p.returncode,p.stderr)
    assert p.returncode==2 and 'fuzzy catalog header' in p.stderr and not (t/'out').exists()
