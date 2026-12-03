"""Optional networked reproduction. Stores no votes, voter attributes or ledger on disk."""
from hashlib import sha256
import io
from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ledger import solve
from pabulib import read_pb
from verify import verify

URL = ("https://raw.githubusercontent.com/pabulib/pabulib_files/"
       "433d5522e8c20f554695f7b18e8567405fcac4b5/pb_files/"
       "France_Toulouse_2022_11_-_Bonhoure_Guilhemery_Chateau_de_lHers_Limayrac_Cote_Pavee.pb")
if __name__ == "__main__":
    with urllib.request.urlopen(URL, timeout=30) as response:
        payload = response.read()
    if sha256(payload).hexdigest() != "2d41da85b25386edc6da5759ddbb7297933608a20d068e3fbe4e86dff3d2259e":
        raise ValueError("public instance does not match the recorded digest")
    e = read_pb(io.StringIO(payload.decode("utf-8-sig"), newline=""))
    result = solve(e)
    verify(e, result)
    assert [r["winner"] for r in result["rounds"]] == ["203", "119", "127"]
    assert result["stop"]["unspent"] == "336000"
    print("Source", URL)
    print("SHA-256", sha256(payload).hexdigest())
    print("Projects", len(e.costs), "ballots", len(e.voters), "budget", e.budget)
    print("Chosen", ", ".join(r["winner"] for r in result["rounds"]))
    print("Unspent", result["stop"]["unspent"], "reason", result["stop"]["reason"])
    print("All rounds, candidate prices, debits, balances and terminal shortfalls verified.")
