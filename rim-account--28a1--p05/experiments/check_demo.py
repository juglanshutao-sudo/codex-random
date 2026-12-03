"""在新目标重算归档演示，逐字节比对所有文件。"""
import filecmp
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ("handcheck", "handcheck.csv", ["--by", "context"]),
    ("west-mersea", "west_mersea.csv", []),
    ("F48D", "west_mersea.csv", ["--fabric", "F48D", "--by", "context"]),
    ("teaching", "west_mersea_teaching.csv", ["--by", "fabric"]),
    ("by-context", "west_mersea.csv", ["--by", "context"]),
]


def render(folder):
    for name, source, args in CASES:
        out = folder / name
        subprocess.run([sys.executable, str(ROOT / "rim_account.py"), str(ROOT / "examples" / source),
                        *args, "--out", str(out)], check=True, stdout=subprocess.PIPE)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp)
        render(dest)
        for name, source, args in CASES:
            expected, actual = ROOT / "demo" / name, dest / name
            archived = {p.name for p in expected.iterdir()}
            created = {p.name for p in actual.iterdir()}
            assert archived == created, (name, archived ^ created)
            for filename in sorted(archived):
                assert filecmp.cmp(expected / filename, actual / filename, shallow=False), (name, filename)
            print(f"{name} · {source} · {len(archived)} 个文件逐字节一致")
