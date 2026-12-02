"""Evaluate frozen replenishment policies under a changed demand-regime persistence."""
import argparse
from dataclasses import replace
from pathlib import Path
from experiment import fit, write_csv
from ledger import Ledger, Scenario
from probe import DEFAULT


def study():
    base = Scenario.read(DEFAULT)
    settings = (.1,.5,.9)
    models = {p:Ledger(replace(base,persistence=p)) for p in settings}
    policies = {p:fit(model) for p,model in models.items()}
    rows=[]
    for trained, policy_set in policies.items():
        for true, model in models.items():
            optimum = policies[true]["optimal"][2] @ model.s.weights()
            for name,(targets,actions,_) in policy_set.items():
                metrics=model.evaluate(actions)
                cost=metrics @ model.s.weights()
                if cost < optimum and abs(cost-optimum) > abs(optimum)*1e-12:
                    raise ArithmeticError("transferred policy beats exact optimum")
                rows.append(dict(training_persistence=trained,actual_persistence=true,policy=name,
                                 low_target=targets[0] if targets else "",high_target=targets[1] if targets else "",
                                 cost=cost,true_optimum=optimum,regret=cost-optimum,
                                 lost_units=metrics[2],expired_units=metrics[3]))
    return rows

if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    write_csv(cli.parse_args().output,study())
