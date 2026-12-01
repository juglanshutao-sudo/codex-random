"""Adjudicate the preregistered study from its persisted CSVs."""
import argparse
import csv
from pathlib import Path


def analyze(root):
    with (root/'summary.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    expected = {'aligned','uniform-material','reversed','isothermal','unequal-widths','off-face','thin-barrier'}
    expected_keys = {(case,method,level) for case in expected for method in ('arithmetic','harmonic') for level in range(5)}
    keys = {(r['case'], r['method'], int(r['level'])) for r in rows}
    if len(rows) != len(expected_keys) or keys != expected_keys:
        raise ValueError('expected the seven cases and five levels in examples/study.json')
    def group(case,methods=('arithmetic','harmonic')):
        return sorted([r for r in rows if r['case']==case and r['method'] in methods],
                      key=lambda r:(r['method'], int(r['level'])))
    def values(rows,field):
        return [float(r[field]) for r in rows]
    def accurate(rows):
        return all(float(r['abs_flux_error']) <= 1e-9*max(1,abs(float(r['q_reference'])))
                   and float(r['centre_error_K'])<=1e-7 for r in rows)
    aligned = group('aligned', ['arithmetic'])
    errors = values(aligned,'flux_error')
    reversed_ok = all(abs(float(a['q_left'])+float(b['q_left'])) < 1e-9*abs(float(a['q_reference']))
                      for a,b in zip(group('aligned'),group('reversed')))
    checks = [
      ('H1 aligned harmonic',accurate(group('aligned',['harmonic']))),
      ('H1 aligned arithmetic positive, >15% at N=4, strictly decreasing',all(e>0 for e in errors)
        and float(aligned[0]['rel_flux_error'])>0.15 and all(a>b for a,b in zip(errors,errors[1:]))),
      ('Control homogeneous',accurate(group('uniform-material'))),
      ('Control reversed flux',reversed_ok),
      ('Control isothermal',all(abs(float(r['q_left']))<=1e-9 for r in group('isothermal'))),
      ('H2 unequal widths harmonic',accurate(group('unequal-widths',['harmonic']))),
      ('H3 off-face harmonic exceeds tolerance at N=4',float(group('off-face',['harmonic'])[0]['rel_flux_error'])>1e-9),
      ('H4 all scaled local balance residuals <= 1e-9',max(values(rows,'scaled_balance'))<=1e-9)]
    for label, passed in checks:
        print(f'{"PASS" if passed else "FAIL"}  {label}')
    print(f"Maximum scaled balance residual = {max(values(rows,'scaled_balance')):.6g}")
    print('Aligned arithmetic relative flux errors =',', '.join(f'{n:.4%}' for n in values(aligned,'rel_flux_error')))
    thin = values(group('thin-barrier',['harmonic']),'rel_flux_error')
    print('Thin-barrier harmonic relative flux errors =',', '.join(f'{n:.4%}' for n in thin))
    return all(passed for _,passed in checks)


def analyze_barrier(root):
    with (root/'summary.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    expected = {(name, method, level) for name in ('thin-barrier', 'thin-barrier-fitted')
                for method in ('arithmetic', 'harmonic') for level in range(5)}
    if len(rows) != len(expected) or {(r['case'], r['method'], int(r['level'])) for r in rows} != expected:
        raise ValueError('expected two barrier cases at five refinement levels')
    fitted = [r for r in rows if r['case']=='thin-barrier-fitted' and r['method']=='harmonic']
    plain = {int(r['cells']):r for r in rows if r['case']=='thin-barrier' and r['method']=='harmonic'}
    checks = [
        ('Fitted mesh preserves every layer, adding two cells per level',
         all(int(r['missed_layers'])==0 and int(r['cells'])==4*2**int(r['level'])+2 for r in fitted)),
        ('Fitted harmonic flux and centre temperatures meet tolerance',
         all(float(r['rel_flux_error'])<=1e-9 and float(r['centre_error_K'])<=1e-7 for r in fitted)),
        ('N=4 and N=16 each miss one layer',all(int(plain[n]['missed_layers'])==1 for n in (4,16))),
        ('N=4 material representation accounts for >99% of error',
         abs(float(plain[4]['material_flux_error']))>0.99*float(plain[4]['abs_flux_error'])),
        ('Signed error components close for every run',
         all(abs(float(r['flux_error'])-float(r['material_flux_error'])-float(r['face_rule_flux_error']))
             <=1e-9*max(1,abs(float(r['q_reference']))) for r in rows))]
    for label, passed in checks:
        print(f'{"PASS" if passed else "FAIL"}  {label}')
    print(f"Fitted maximum relative flux error = {max(float(r['rel_flux_error']) for r in fitted):.6g}")
    return all(passed for _,passed in checks)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    parser.add_argument('--barrier',action='store_true',help='evaluate examples/barrier.json intervention')
    args = parser.parse_args()
    runner = analyze_barrier if args.barrier else analyze
    raise SystemExit(0 if runner(args.results) else 1)
