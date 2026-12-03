"""V2：两种指数计费口径的可复算对照，证书开销独立。"""
import json
from collections import Counter
from experiment import workloads
from orbit import run


def compare():
    samples = dict(workloads(), single_23=[(1,23)])
    for name, pairs in samples.items():
        queries = [dict(base=10, num=a, den=q) for a,q in pairs]
        for policy in ("shared", "none"):
            for model in ("unit", "halvings"):
                report = run(queries, policy, model)
                audit = Counter()
                for row in report["rows"]:
                    audit.update(row["audit_cost"])
                yield dict(name=name, policy=policy, model=model, total=report["total"],
                           cost=report["total_by_event"], total_audit=audit,
                           sign_reversals=report["sign_reversals"], agreements=report["agreements"])


if __name__ == "__main__":
    for record in compare():
        print(json.dumps(record))
