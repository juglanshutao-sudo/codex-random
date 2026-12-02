# Adapted from the first independent review by /root/p11.
import json,sys,subprocess
from pathlib import Path
cli=Path(sys.argv[1]).resolve()/'kiln.py'
d=Path(sys.argv[2]).resolve()
d.mkdir(parents=True, exist_ok=True)
def run(action,path,ops=None):
 p=subprocess.run([sys.executable,'-B',str(cli),action,str(path)]+(['-'] if ops is not None else []),input=json.dumps(ops,ensure_ascii=False) if ops is not None else '',capture_output=True,text=True)
 return p.returncode,json.loads(p.stdout or p.stderr)
if __name__=='__main__':
 p=d/'source.jk';p.unlink(missing_ok=True)
 run('append',p,[['set','鉱','37']]);end=p.stat().st_size
 run('append',p,[['set','oxide','green'],['del','鉱']]);data=p.read_bytes();a=data[end:]
 for name,tail in [('zero-complete-length',a[:12]+bytes(4)),('impossible-json-start',a[:24]+b'[!')]:
  path=d/(name+'.jk');path.write_bytes(data[:end]+tail)
  print(name,'before:',run('inspect',path),'repair:',run('repair',path))
