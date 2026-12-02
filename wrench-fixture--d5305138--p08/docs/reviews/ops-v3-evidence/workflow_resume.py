"""Resume after reviewer-only harness typo; preserve all 43 real prior commands.

workflow-run.log records the original KeyError ('seed' vs the actual
'seed_coefficients_exact'). No product behavior failed in those 43 commands.
"""
from pathlib import Path
source = (Path(__file__).resolve().parent / 'workflow.py').read_text()
exec(compile(source.split('# Build a real wheel')[0], 'workflow.py:definitions', 'exec'))
records = load(W / 'commands.json')
assert len(records) == 43
started = records[0]['started_utc']
edited = load(W / 'edited.json')
budget_report = load(W / 'budget-one/certificate.json')
wheel, = (W / 'wheels').glob('*.whl')
roundtrips = [same(W / a, W / b) for a, b in [
    ('edited-refine', 'edited-reopened'), ('bench-refine', 'bench-reopened'),
    ('legacy-analysis', 'legacy-reopened')]]
exec(compile('# Rehash every' + source.split('# Rehash every', 1)[1], 'workflow.py:remaining', 'exec'))
