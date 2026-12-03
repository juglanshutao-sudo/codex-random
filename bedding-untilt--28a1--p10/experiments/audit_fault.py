"""在临时数据副本中插入单个外部参考错误，观察命令和退出码。"""
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    data = Path(tmp)/'data'
    shutil.copytree(root/'data', data)
    path = data/'pmagpy/di_tilt.out'
    path.write_text(path.read_text().replace('37.5','47.5',1))
    cmd = [sys.executable,'-B',str(root/'audit_examples.py'),'--data',str(data)]
    print('di_tilt.out row 1: 37.5 -> 47.5')
    print('$',*cmd,flush=True)
    run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(run.stdout,end='')
    print('exit =',run.returncode)
    if run.returncode != 1 or 'di_tilt.out:1 row-001' not in run.stdout:
        raise SystemExit('故障没有被定位')
