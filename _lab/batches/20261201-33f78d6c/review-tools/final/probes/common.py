from pathlib import Path
import subprocess,json,sys,tempfile,hashlib
base=Path.cwd()
def setup(num):
    return next(base.glob('*--p'+num)),Path(tempfile.mkdtemp(prefix='p'+num+'-',dir=base))
def run(script,*args,code=0):
    args=[str(i) for i in args]
    r=subprocess.run([sys.executable,'-B',str(script),*args],capture_output=True,text=True)
    if r.returncode!=code:
        raise RuntimeError((args,r.returncode,r.stderr,r.stdout[:500]))
    return r
def writej(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8'); return path
def sh(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
