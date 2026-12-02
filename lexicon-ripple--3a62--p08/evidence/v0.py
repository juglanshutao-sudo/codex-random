"""Known-schema baseline independent of the CSVW engine."""
import argparse
import csv
import json
from pathlib import Path


def rows(directory, name):
    with (directory / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return {r['ID']: r for r in csv.DictReader(f)}


def check(a, b):
    old, new = [rows(d, 'parameters') for d in (a, b)]
    forms, later = [rows(d, 'forms') for d in (a, b)]
    mapped = {k: [old[k]['Concepticon_ID'], new[k]['Concepticon_ID']]
              for k in sorted(old.keys() & new.keys())
              if old[k]['Concepticon_ID'] != new[k]['Concepticon_ID']}
    assert mapped == {'125_hair': ['1040', '2648'], '173_wall': ['933', '3830']}
    assert forms.keys() == later.keys() and len(forms) == 4546
    shared = set(next(iter(forms.values()))) & set(next(iter(later.values())))
    common_changes = sum(any(forms[k][c] != later[k][c] for c in shared) for k in forms)
    assert common_changes == 0
    affected = {p: sum(f['Parameter_ID'] == p for f in forms.values()) for p in mapped}
    assert affected == {'125_hair': 9, '173_wall': 9}
    return dict(mappings=mapped, affected=affected, forms=[len(forms), len(later)],
                common_column_rows_changed=common_changes, form_count_delta=0,
                later_only_form_columns=sorted(set(next(iter(later.values()))) - shared))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('before', type=Path)
    p.add_argument('after', type=Path)
    args = p.parse_args()
    print(json.dumps(check(args.before, args.after), indent=2))
