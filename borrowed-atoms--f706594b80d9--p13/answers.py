"""Build principal solution reports and independently checked ground witnesses."""
from check import all_variables, failed_goals
from syntax import Abs, Atom, show
from unify import apply, solve


def checked_witness(goals, result):
    params = all_variables(goals) - result.substitution.keys()
    # A closed tree always satisfies residual atom freshness.
    witness = {name: Abs("w", Atom("w")) for name in params}
    witness.update({v: apply(t, witness) for v, t in result.substitution.items()})
    checks = failed_goals(goals, result.substitution, result.fresh)
    if checks or failed_goals(goals, witness):
        raise RuntimeError("independent semantic check failed")
    return params, witness


def report(goals):
    result = solve(goals)
    data = dict(format="borrowed-atoms/1", status="unsatisfiable" if result.conflict else "solved",
                trace=result.trace)
    if result.conflict:
        data["conflict"] = result.conflict
        return data
    params, witness = checked_witness(goals, result)
    data.update(substitution={v: show(t) for v, t in sorted(result.substitution.items())},
                parameters=sorted(params), freshness=[f"{a} # {v}" for a, v in sorted(result.fresh)],
                witness={v: show(t) for v, t in sorted(witness.items())},
                verified_goals=len(goals))
    return data
