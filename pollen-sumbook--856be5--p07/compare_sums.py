"""Compare two denominator policies on the same original observations."""
import argparse
import csv
import sys
from pathlib import Path
from pollen import Ledger


def changes(folder, alternative):
    left, right = Ledger(folder), Ledger(folder,alternative)
    if left.policy.keys() != right.policy.keys():
        raise ValueError('both policies must declare the same taxa')
    changed = [t for t in sorted(left.policy) if left.policy[t]['in_sum'] != right.policy[t]['in_sum']]
    for prep in sorted(left.preps):
        values = left.values(prep)
        right_rows = {audit[4]: (profile, audit) for profile, audit in right.compute(prep)}
        for profile, audit in left.compute(prep):
            t = audit[4]
            after, options = right_rows[t]
            yield dict(prep=prep,taxon=t,old_sum=audit[7],new_sum=options[7],old_percent=profile[0][6],
                       new_percent=after[0][6],old_status=profile[0][-1],new_status=after[0][-1],
                       added_taxa='|'.join(k for k in changed if right.policy[k]['in_sum']=='1'),
                       removed_taxa='|'.join(k for k in changed if right.policy[k]['in_sum']=='0'),
                       unknown_changed_counts='|'.join(k for k in changed if values[k] is None))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('alternative',type=Path)
    a=p.parse_args()
    try:
        writer=None
        for row in changes(a.folder,a.alternative):
            if writer is None:
                writer=csv.DictWriter(sys.stdout,fieldnames=row,lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
    except (ValueError,OSError,csv.Error) as e:
        p.error(str(e))
