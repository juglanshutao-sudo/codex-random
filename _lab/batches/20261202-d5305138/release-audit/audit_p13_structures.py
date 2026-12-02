#!/usr/bin/env python3
"""Inspect final P13 raw record counters without rerunning the domain campaign."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COMMIT = '684161a9fe9e6bff7257b27c57c1a2c004ac352e'
PREFIX = 'shutterwatch--d5305138--p13/docs/reviews/creative-v3-evidence/'

def raw(rel):
    return subprocess.check_output(['git', 'show', COMMIT + ':' + PREFIX + rel], cwd=ROOT)

def read(rel):
    return json.loads(raw(rel))

paths = ['oracles-02/independent-sound-graph.json',
         'oracles-02/hidden-player-and-array-order-counterfactual.json',
         'manual-pty/raw-pty-index.json', 'flows-01/result.json']
s, h, pty, f = [read(p) for p in paths]
assert len(s['cases']) == s['passed'] == 96 and all(x['equal'] for x in s['cases'])
assert len(h['cases']) == 48 and len(h['baseline_full_trace']) == 30
assert h['total_counterfactual_ticks'] == 1440
assert all(x['same_guard_and_report_trajectory'] for x in h['cases'])
assert h['no_guard_sees_any_hidden_player']
assert len(pty['real_processes']) == 4 and all(x['exit_code'] == 0 for x in pty['real_processes'])
assert pty['all_rendered_frames_fit_80_by_40'] and pty['watch_45_to_46_to_45_exact_return']
assert f['campaign']['actions'] == 721 and f['campaign']['tick'] == 286
assert len(f['campaign_chapters']) == 8
assert sum(x['tick'] for x in f['campaign_chapters']) == 1772
assert f['campaign']['completed'] == list(range(8)) and f['campaign']['support'] == 8
assert f['legacy_auto_replay']['actions'] == 723 and f['legacy_auto_replay']['rules'] == 1
assert f['legacy_auto_replay']['old_bytes_unchanged']
assert f['campaign_new_process_resume']['all_actions_and_final_digest_identical']
assert all(x['history_and_final_digest_identical'] for x in f['cooperation_new_process_resume'])
assert f['tamper_rejected'] and f['complete']

result = {
    'scope': 'Independent inspection of actual fixed raw evidence structures; no claim to have personally rerun the creative reviewer full campaign or PTYs.',
    'commit': COMMIT, 'auditor': '/root/release_audit',
    'raw_files': {x: hashlib.sha256(raw(x)).hexdigest() for x in paths},
    'sound_graph_cases': 96, 'counterfactual_combinations': 48, 'counterfactual_ticks': 1440,
    'real_pty_processes': 4, 'all_pty_exits': 0,
    'campaign_total_ticks': sum(x['tick'] for x in f['campaign_chapters']),
    'current_campaign': f['campaign'], 'legacy_auto_replay': f['legacy_auto_replay'],
    'campaign_chapters': f['campaign_chapters'],
    'campaign_new_process_resume': f['campaign_new_process_resume'],
    'cooperation_new_process_resume': f['cooperation_new_process_resume'],
    'negative_branch_status': {k: f[k] for k in ['capture', 'cooperation-capture', 'cooperation-escape', 'deadline']},
    'audit_harness_correction': 'An initial exploratory assertion mistook final-chapter tick=286 for campaign cumulative ticks=1772. Inspection of the eight preserved chapter records corrected the auditor aggregation. No production or reviewer evidence changed.'
}
(HERE / 'preintegration-684161' / 'p13-raw-structure.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: result[k] for k in ['commit', 'sound_graph_cases', 'counterfactual_ticks',
                                      'real_pty_processes', 'campaign_total_ticks']}, ensure_ascii=False))
