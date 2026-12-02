"""复跑预登记的工作负载，写出紧凑的原始逐项证据至标准输出。"""
import json
from orbit import ARMS, run


def workloads():
    cold = [3, 9, 11, 27, 37]
    return {
        'short': [(1, m) for m in cold],
        'mixed': [(1, m) for m in cold + [97, 193, 389, 983, 997]],
        'dense': [([1, -1, 3, 7][i % 4], 97 * 2 ** (i % 4)) for i in range(48)]}


def experiment():
    for name, sample in workloads().items():
        stream = [dict(base=10, num=num, den=den) for num, den in sample]
        for policy in ('none', 'shared'):
            report = run(stream, policy)
            for i, row in enumerate(report.pop('rows'), 1):
                print(json.dumps(dict(workload=name, policy=policy, i=i, query=row['query'],
                                      shape=[row['prefix'], row['period']], agreement=row['agreement'],
                                      cost=row['cost'], audit=row['audit_cost'], cumulative=row['cumulative'])))
            print(json.dumps(dict(workload=name, summary=report)))


if __name__ == "__main__":
    experiment()
