"""Replay two bounded searches and one rejected certificate after zero stripping."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from unity import factor
from verify import audit, explain

for bounds in ([3,6], [10**5,10**20]):
    spec = {"coefficients":[1,0,1],"orders":bounds}
    cert = factor(spec)
    explain(cert, audit(spec,cert))
    print()
spec = {"coefficients":[0]*384+[1,1,1],"orders":[1,10**9]}
cert = factor(spec)
cert["cofactor"].pop(0)
try:
    audit(spec,cert)
except ValueError as error:
    print("Rejected altered certificate:", error)
else:
    raise AssertionError("forged certificate accepted")
