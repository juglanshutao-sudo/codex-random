"""Compare the current planner with the independent tiny-ledger exhaustive oracle."""
import sys
from pathlib import Path
from time import perf_counter

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
sys.path.insert(0,str(root/"tests"))
from test_plans import oracle, balanced_profiles, balances
from plans import make_plan
from audit import check_plan

profiles = better = avoided = 0
for debts,credits in balanced_profiles():
    b = balances(debts,credits)
    moves,info = make_plan(b,"auto")
    greedy,_ = make_plan(b,"greedy")
    assert len(moves) == oracle(debts,credits)
    profiles += 1
    better += len(greedy) > len(moves)
    avoided += len(greedy)-len(moves)
print(f"{profiles} small balance profiles; {better} strict improvements; {avoided} total avoided payments; 0 differences from exhaustive transfer-amount oracle.")
b = balances([13,11,11,8,7,6,5,3], [19,14,9,6,5,5,4,2])
start = perf_counter()
moves,info = make_plan(b,"exact")
elapsed = perf_counter()-start
check_plan(b,info,len(moves))
print(f"16 nonzero members: {len(moves)} transfers, {info['proof']}, {elapsed:.3f}s solver wall time in this run.")
