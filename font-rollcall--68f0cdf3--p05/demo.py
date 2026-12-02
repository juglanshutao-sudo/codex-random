"""Run a reproducible release rehearsal. Only temporary font copies are written."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent


def run():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        regular = ROOT / "samples" / "NotoSansThai-Regular.ttf"
        bold = ROOT / "samples" / "NotoSansThai-Bold.ttf"
        shutil.copy(regular, folder / "book.ttf")
        with TTFont(bold) as font:
            for record in font["name"].names:
                if record.nameID == 6:
                    record.string = "NotoSansThai-Regular".encode(record.getEncoding())
            font["OS/2"].fsSelection &= ~32
            font.save(folder / "headings.ttf")
        for label, expected in (("混入错误导出的标题字体", 1), ("换回原始 Bold 后", 0)):
            if expected == 0:
                shutil.copy(bold, folder / "headings.ttf")
            result = subprocess.run([sys.executable, str(ROOT / "rollcall.py"), "."],
                                    cwd=folder, capture_output=True, text=True)
            print(label, "\n" + result.stdout + f"exit={result.returncode}")
            if result.returncode != expected:
                raise RuntimeError(result.stderr or "意外退出码")


if __name__ == "__main__":
    run()
