"""复核独立评审的两个发布者时序；Python 进程在导出中途创建同名空目录。"""
from pathlib import Path
import subprocess
import sys
import tempfile
import time

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as scratch:
    directory = Path(scratch)
    data, target = directory / "input.csv", directory / "ownership"
    with data.open("w", encoding="utf-8") as f:
        f.write("batch_id,context,fabric,form,sherds,weight_g,rim_status,rim_pct\n")
        for i in range(16000):
            f.write(f"{i},F22,DJ,未载,1,1,unrecorded,\n")
    process = subprocess.Popen([sys.executable, str(root / "rim_account.py"), str(data),
                                "--out", str(target)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
    try:
        deadline = time.monotonic() + 20
        while not list(directory.glob("tmp*/report/records.csv")):
            if time.monotonic() > deadline or process.poll() is not None:
                raise RuntimeError("未观察到临时明细写入窗口")
            time.sleep(0.001)
        target.mkdir()
        inode = target.stat().st_ino
        _, err = process.communicate(timeout=20)
        assert process.returncode == 2 and "输出路径已存在" in err, err
        assert target.stat().st_ino == inode and not list(target.iterdir())
        print("输入 16000 批；观察到临时 records.csv 后，竞争进程创建同名空目录")
        print("退出码 2；已存在诊断；目标 inode 相同，目录仍为空：通过")
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()
