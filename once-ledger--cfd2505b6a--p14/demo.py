"""一次展示成功、双花、预算耗尽、独立反证复验，可从任意目录运行。"""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def main():
    with TemporaryDirectory() as directory:
        cert = str(Path(directory) / "proof.json")
        for title, args, expected in (
            ("交付两张票", ["ledger.py", "check", "examples/counter.once", "-o", cert], 0),
            ("另一进程重建推导树", ["verify.py", "examples/counter.once", cert], 0),
            ("擅自复用许可证", ["ledger.py", "check", "examples/double_function.once"], 2),
            ("四单位预算试制零件", ["ledger.py", "solve", "examples/production.once", "--work", "4"], 3),
            ("寻找守恒矛盾", ["ledger.py", "solve", "examples/refuted.once", "-o", cert], 1),
            ("核验反证", ["verify.py", "examples/refuted.once", cert], 0),
            ("二换三的兑换台", ["ledger.py", "solve", "examples/exchange_ratio.once", "-o", cert], 1),
            ("重算两种券的总权重", ["verify.py", "examples/exchange_ratio.once", cert], 0),
            ("反向兑换保持总权重", ["ledger.py", "solve", "examples/exchange_reverse.once", "--depth", "2"], 3),
        ):
            print(f"\n{title}\n$ python3 " + " ".join("CERT.json" if s == cert else s for s in args), flush=True)
            result = subprocess.run([sys.executable, *args], cwd=ROOT, stderr=subprocess.STDOUT)
            if result.returncode != expected:
                raise SystemExit(f"预期退出码 {expected}，实际 {result.returncode}")


if __name__ == "__main__":
    main()
