"""Run the full operator workflow, including a logged correction and a fresh export."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys

from records import DECISION_FIELDS, write_csv

SOURCE = Path(__file__).resolve().parent


def command(*args):
    subprocess.run([sys.executable,str(SOURCE/"motion_states.py"),*map(str,args)],check=True)


def demo(out):
    out.mkdir(parents=True,exist_ok=False)
    train = SOURCE/"examples/compressor-train.csv"
    test = SOURCE/"examples/compressor-holdout.csv"
    model = out/"model.json"
    command("train",train,model)
    command("decode",model,test,out/"initial")
    with (out/"initial/review-template.csv").open() as f:
        candidates = list(csv.DictReader(f))
    with (out/"initial/points.csv").open() as f:
        points = list(csv.DictReader(f))
    with (SOURCE/"examples/compressor-log.csv").open() as f:
        log = {int(r["tick"]):r["true_state"] for r in csv.DictReader(f)}
    for row in candidates:
        chosen = next((tick for tick in range(int(row["start"]),int(row["end"])+1)
                      if points[tick]["viterbi"] != log[tick]), None)
        if chosen is not None:
            row.update(start=chosen,end=chosen,state=log[chosen],reviewer="演示值班员",
                       note="与冻结的模拟班次运行日志交叉核对")
            write_csv(out/"decisions.csv",DECISION_FIELDS,[row])
            break
    else:
        raise RuntimeError("演示数据没有可校正的疑点")
    command("decode",model,test,out/"reviewed","--decisions",out/"decisions.csv")
    print(f"采样号 {chosen}  初值 S{points[chosen]['viterbi']}  复核 S{log[chosen]}")
    print("原始结果 initial/ · 复核凭据 decisions.csv · 复核结果 reviewed/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path,help="新的输出目录")
    demo(parser.parse_args().output)
