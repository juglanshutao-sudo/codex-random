"""Build a fresh user-visible report without overwriting earlier outputs."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

base = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description="使用 DejaVu Sans 的两个真实字重跑通补丁、插值和编译")
parser.add_argument("--out", type=Path, help="新的演示目录，省略时使用临时目录")
args = parser.parse_args()
if args.out is None:
    output = Path(tempfile.mkdtemp(prefix="glif-study-"))
else:
    output = args.out.resolve()
    output.mkdir(parents=True,exist_ok=False)
pair = ["--designspace",str(base/"samples/Study.designspace"),"--glyph","B"]
subprocess.run([sys.executable,str(base/"glifmatch.py"),"analyze",*pair,"-o",output/"patch.json"],check=True)
subprocess.run([sys.executable,str(base/"glifmatch.py"),"review",*pair,"--patch",output/"patch.json",
                "-o",output/"review.html"],check=True)
subprocess.run([sys.executable,str(base/"glifmatch.py"),"apply",*pair,"--patch",output/"patch.json",
                "-o",output/"result"],check=True)
subprocess.run([sys.executable,str(base/"verify_demo.py"),output/"result"],check=True)
print(output/"review.html",output/"result/preview.svg")
