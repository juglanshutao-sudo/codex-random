"""Independent real-process installation, editing, persistence and tamper review.

All writes stay in this review's evidence directory. Initial source is a Git-frozen
copy; P08_RUNTIME/P08_WORKFLOW_NAME can bind a later explicitly frozen revision.
"""
from pathlib import Path
from datetime import datetime, timezone
from copy import deepcopy
import csv, hashlib, json, math, os, subprocess, sys, time

E = Path(__file__).resolve().parent
R = Path(os.environ.get('P08_RUNTIME', str(E / 'frozen-runtime')))
W = E / os.environ.get('P08_WORKFLOW_NAME', 'workflow')
W.mkdir(exist_ok=True)
I = W / 'installed'
records = []
started = datetime.now(timezone.utc).isoformat()

def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')

def run(args, expected=0, cwd=None, pythonpath=None, timeout=55):
    argv = list(map(str, args))
    cwd = Path(cwd or W)
    env = dict(os.environ, PYTHONPATH=str(pythonpath or I), PYTHONDONTWRITEBYTECODE='1')
    t0 = datetime.now(timezone.utc).isoformat(); clock = time.perf_counter()
    proc = subprocess.Popen(argv, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    killed = False
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        killed = True; proc.kill(); out, err = proc.communicate()
    entry = dict(index=len(records) + 1, argv=argv, cwd=str(cwd),
        environment_override={k: env[k] for k in ['PYTHONPATH', 'PYTHONDONTWRITEBYTECODE']},
        started_utc=t0, completed_utc=datetime.now(timezone.utc).isoformat(),
        wall_seconds=time.perf_counter()-clock, exit_code=proc.returncode,
        timeout_kill=killed, stdout=out, stderr=err)
    records.append(entry); dump(W / 'commands.json', records)
    accepted = {expected} if isinstance(expected, int) else set(expected)
    assert not killed and proc.returncode in accepted, entry
    return entry

def cli(*args, **kw):
    return run([sys.executable, '-m', 'wrench_fixture', *args], **kw)

def load(path):
    return json.loads(path.read_text())

def hashes(path):
    return {str(p.relative_to(path)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(path.rglob('*')) if p.is_file()}

def same(first, second):
    a, b = hashes(first), hashes(second)
    assert a == b, {'first': a, 'second': b}
    return {'first': str(first), 'second': str(second), 'files': a}

def rehash(report):
    report.pop('report_sha256', None)
    report['report_sha256'] = hashlib.sha256(json.dumps(report, ensure_ascii=False,
        sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
    return report

# Build a real wheel and use its installed entry points outside the source tree.
run([sys.executable, '-m', 'pip', 'wheel', '--no-deps', '--no-index',
     '--no-build-isolation', '--wheel-dir', W / 'wheels', R], pythonpath=R)
wheel, = (W / 'wheels').glob('*.whl')
run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--target', I, wheel], pythonpath=R)
cli('--version')
run([I / 'bin/wrench-fixture', '--version'])
cli('init', W / 'initial.json')
initial_bytes = (W / 'initial.json').read_bytes()
cli('init', W / 'initial.json', expected=2)
assert (W / 'initial.json').read_bytes() == initial_bytes
cli('validate', W / 'initial.json')
cli('edit', W / 'initial.json', '--out', W / 'edited.json', '--name', '夹具复核 — asymmetric jaws',
    '--position-m', 'left=-0.06,0.003', '--position-m', 'right=0.055,-0.002',
    '--normal', 'left=1,0.1', '--mu', 'left=0.4', '--cap', 'left=55', '--cap', 'right=45')
edited = load(W / 'edited.json')
assert edited['contacts'][0]['position'] == [-.06, .003]
assert edited['contacts'][1]['position'] == [.055, -.002]
assert abs(math.hypot(*edited['contacts'][0]['normal']) - 1) < 5e-15
assert edited['units'] == {'position': 'm', 'force': 'N', 'moment': 'N*m'}
cli('validate', W / 'edited.json')
cli('edit', W / 'edited.json', '--out', W / 'disabled.json', '--disable', 'right', '--name', 'Disabled control')
cli('edit', W / 'disabled.json', '--out', W / 'enabled.json', '--enable', 'right', '--name', edited['name'])
assert (W / 'edited.json').read_bytes() == (W / 'enabled.json').read_bytes()

roundtrips = []
cli('refine', W / 'edited.json', '--case', 'lift', '--budget', 32, '--tolerance', '0.000001', '--out', W / 'edited-refine')
cli('replay', W / 'edited-refine/design.resolved.json', W / 'edited-refine/certificate.json', '--out', W / 'edited-audit.json')
cli('refine', W / 'edited-refine/design.resolved.json', '--case', 'lift', '--budget', 32, '--tolerance', '0.000001', '--out', W / 'edited-reopened')
roundtrips.append(same(W / 'edited-refine', W / 'edited-reopened'))

bench = R / 'examples/bench_fixture.json'
cli('refine', bench, '--case', 'drilling', '--budget', 32, '--tolerance', '.05', '--out', W / 'bench-refine')
cli('refine', W / 'bench-refine/design.resolved.json', '--case', 'drilling', '--budget', 32, '--tolerance', '.05', '--out', W / 'bench-reopened')
roundtrips.append(same(W / 'bench-refine', W / 'bench-reopened'))
cli('refine', W / 'initial.json', '--budget', 1, '--tolerance', 0, '--out', W / 'budget-one', expected=3)
budget_report = load(W / 'budget-one/certificate.json')
assert budget_report['status'] == 'budget_exhausted' and budget_report['target_met'] is False
assert budget_report['query_count'] == 1 and budget_report['hausdorff_upper_n'] > 0

empty = load(W / 'initial.json'); empty['load_cases'][0]['wrench'][2] = 3
dump(W / 'empty.json', empty)
cli('refine', W / 'empty.json', '--case', 'lift', '--out', W / 'empty-refine')
assert load(W / 'empty-refine/certificate.json')['status'] == 'empty'
cli('refine', W / 'initial.json', '--disable', 'left', '--disable', 'right', '--out', W / 'disabled-point')
assert load(W / 'disabled-point/certificate.json')['query_count'] == 0

# Actual old analyzer, all load cases, finite-capacity and tolerance export.
cli('analyze', bench, '--samples', 16, '--out', W / 'legacy-analysis')
cli('analyze', W / 'legacy-analysis/design.resolved.json', '--samples', 16, '--out', W / 'legacy-reopened')
roundtrips.append(same(W / 'legacy-analysis', W / 'legacy-reopened'))
cli('analyze', bench, '--samples', 8, '--require-feasible', '--no-render', '--out', W / 'require-feasible', expected=4)
legacy = load(W / 'legacy-analysis/report.json')
assert legacy['force_closure']['force_closure'] is True
case_map = {c['id']: c for c in legacy['cases']}
assert case_map['overturn']['nominal']['status'] == 'infeasible_certified'
assert case_map['uplift']['nominal']['status'] == 'feasible'
assert case_map['uplift']['tolerance']['requested_box_feasible'] is False
assert len(list(csv.DictReader((W / 'legacy-analysis/summary.csv').open()))) == 4
cli('compare', W / 'initial.json', W / 'edited.json', '--out', W / 'comparison')
assert load(W / 'comparison/comparison.json')['same_scenarios_verified'] is True
assert len(list(csv.DictReader((W / 'comparison/comparison.csv').open()))) == 6
cli('compare', W / 'initial.json', bench, '--out', W / 'bad-comparison', expected=2)
assert not (W / 'bad-comparison').exists()
for parameter, values in [('load','0,1,3'), ('mu','0,0.25,0.75'), ('cap','0,20,60')]:
    extra = [] if parameter == 'load' else ['--contact', 'left']
    cli('scan', W / 'initial.json', '--case', 'lift', '--parameter', parameter, '--values', values,
        *extra, '--out', W / ('scan-' + parameter))
    assert len(list(csv.DictReader((W / ('scan-' + parameter) / 'scan.csv').open()))) == 3

# Invalid inputs must not replace an existing edited design or valid output folder.
before_design = (W / 'edited.json').read_bytes()
for extra in [ ['--normal','left=0,0'], ['--position-m','ghost=1,2'], ['--cap','left=-1'],
    ['--mu','left=nan'], ['--normal','left=1,2,3'], ['--mu','left=0.5','--mu','left=0.6'] ]:
    cli('edit', W / 'initial.json', '--out', W / 'edited.json', *extra, expected=2)
    assert (W / 'edited.json').read_bytes() == before_design
before_export = hashes(W / 'bench-refine')
for extra in [['--budget',0], ['--budget',129], ['--tolerance','-1'], ['--tolerance','nan'], ['--case','absent']]:
    cli('refine', bench, '--out', W / 'bench-refine', *extra, expected=2)
    assert hashes(W / 'bench-refine') == before_export
cli('analyze', bench, '--samples', 0, '--out', W / 'invalid-samples', expected=2)
assert not (W / 'invalid-samples').exists()
cli('scan', W / 'initial.json', '--parameter', 'load', '--values', '1,1', '--out', W / 'invalid-scan', expected=2)
assert not (W / 'invalid-scan').exists()
dup = (W / 'initial.json').read_text().replace('"schema_version": 1,', '"schema_version": 1, "schema_version": 1,', 1)
(W / 'duplicate-design.json').write_text(dup)
cli('validate', W / 'duplicate-design.json', expected=2)

# Standalone replay works under -S (no installed site-packages), using this wheel only.
run([sys.executable, '-S', '-m', 'wrench_fixture.replay', W / 'bench-refine/design.resolved.json', W / 'bench-refine/certificate.json'])
cli('replay', W / 'initial.json', W / 'bench-refine/certificate.json', expected=4)

# Rehash every mathematical mutation, so checksums cannot substitute for verification.
good = load(W / 'bench-refine/certificate.json')
mutations = {}
def changed(name, fn, base=good):
    r = deepcopy(base); fn(r); mutations[name] = rehash(r)

changed('finite-cap-overrun', lambda r: r['samples'][0]['coefficients_exact'][0].__setitem__(0, '999999'))
changed('seed-moment', lambda r: r['seed_coefficients_exact'][0].__setitem__(0, '1'))
changed('dual-upper', lambda r: r['samples'][0].__setitem__('support_exact', '999999'))
changed('dual-multiplier', lambda r: r['samples'][0].__setitem__('multiplier_exact', '123456789'))
changed('inner-point', lambda r: r['inner_vertices_exact'][0].__setitem__(0, '999999'))
changed('outer-point', lambda r: r['outer_vertices_exact'][0].__setitem__(1, '999999'))
changed('outer-area', lambda r: r.__setitem__('area_outer_exact', '0'))
changed('history-gap', lambda r: r['trace'][0].__setitem__('hausdorff_squared_upper_exact', '0'))
changed('query-count', lambda r: r.__setitem__('query_count', r['query_count'] + 1))
changed('normal-model', lambda r: r.__setitem__('normal_norm_squared_deviation_exact', '1'))
changed('raw-lp-residual', lambda r: r['samples'][0]['lp'].__setitem__('moment_residual_exact', '1'))
changed('noncanonical-rational', lambda r: r['samples'][0].__setitem__('support_exact', '2/2'))
changed('inward-distance', lambda r: r.__setitem__('hausdorff_upper_n', 0), budget_report)
changed('false-target', lambda r: (r.__setitem__('target_met', True), r.__setitem__('status', 'target_met')), budget_report)
attack_results = []
for name, report in mutations.items():
    file = W / 'tamper' / (name + '.json'); dump(file, report)
    design = W / ('budget-one' if name in {'inward-distance', 'false-target'} else 'bench-refine') / 'design.resolved.json'
    result = run([sys.executable, '-S', '-m', 'wrench_fixture.replay', design, file], expected=4)
    audit = json.loads(result['stdout']); assert audit['passed'] is False
    attack_results.append({'name': name, 'error': audit['error'], 'command_index': result['index']})
dup_certificate = (W / 'bench-refine/certificate.json').read_text().replace('"budget": 32,', '"budget": 32, "budget": 32,', 1)
(W / 'duplicate-certificate.json').write_text(dup_certificate)
run([sys.executable, '-S', '-m', 'wrench_fixture.replay', W / 'bench-refine/design.resolved.json', W / 'duplicate-certificate.json'], expected=2)

run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=R, pythonpath=R)
result = dict(reviewer='/root/review_ops', implementation_participation=False,
    source_runtime=str(R), started_utc=started, completed_utc=datetime.now(timezone.utc).isoformat(),
    commands=len(records), roundtrips=roundtrips, installed_wheel_sha256=hashlib.sha256(wheel.read_bytes()).hexdigest(),
    rehashed_attacks=attack_results, unicode_edited_name=edited['name'],
    standalone_site_packages_disabled_replay=True, finite_capacity_and_uncertainty_checked=True,
    invalid_edits_and_exports_unchanged=True, outcome='pass', visual_review_pending=True)
dump(W / 'summary.json', result)
print(json.dumps({k:v for k,v in result.items() if k not in ['roundtrips','rehashed_attacks']},ensure_ascii=False,indent=2))
