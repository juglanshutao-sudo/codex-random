"""复现评审输入，逐位检查导出的分数分子与分母；大文件仅存于临时目录。"""
from decimal import Decimal
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

project = Path(__file__).resolve().parents[1]


def from_wire(s):
    numerator, _, denominator = s.partition("/")
    return F(int(Decimal(numerator)), int(Decimal(denominator or "1")))


with TemporaryDirectory() as directory:
    path = Path(directory) / "case.json"
    for denominator in [1, 1000000000000000003]:
        case = {"m": 2, "scheme": "abba", "times": [f"{10**18+i}/{denominator}" for i in range(4)],
                "coefficients": [0]*240+[1]}
        path.write_text(json.dumps(case))
        proc = subprocess.run([sys.executable, "-B", str(project / "weigh.py"), str(path)], capture_output=True)
        if proc.returncode:
            raise RuntimeError(proc.stderr.decode())
        report = json.loads(proc.stdout)
        expected = [F(10**18+i, denominator)**240 for i in range(4)]
        assert [from_wire(r["reading"]) for r in report["readings"]] == expected
        direct = (expected[0]-expected[1]-expected[2]+expected[3])/2
        assert from_wire(report["predicted_bias"]) == from_wire(report["observed_bias"]) == direct
        assert report["certificate_matches"] is True
        field = report["readings"][0]["reading"]
        numerator, _, den = field.partition("/")
        print(f"input_denominator={denominator} exit=0 numerator_digits={len(numerator)} "
              f"denominator_digits={len(den or '1')} bytes={len(proc.stdout)} "
              f"sha256={sha256(proc.stdout).hexdigest()} exact=True")

    path.write_text('{"m": 7, "coefficients": [0,1]}')
    proc = subprocess.run([sys.executable, "-B", str(project / "weigh.py"), str(path)], capture_output=True)
    assert proc.returncode == 2 and not proc.stdout
    print(f"invalid_m exit={proc.returncode} diagnostic={proc.stderr.decode().strip()}")
