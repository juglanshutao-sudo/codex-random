import json
from pathlib import Path
p=Path('docs/reviews/research-b-v3-evidence');old=json.loads(Path('docs/reviews/research-b-v1-evidence/source-manifest.json').read_text());new=json.loads((p/'source-manifest.json').read_text());a={r['path']:r['sha256'] for r in old['files']};b={r['path']:r['sha256'] for r in new['files']};unchanged=[k for k in ('bridge_ratio/model.py','bridge_ratio/propagate.py','bridge_ratio/moments.py','tests/test_core.py','protocol.json') if a[k]==b[k]];assert len(unchanged)==5
for name in ('cells.json','map.csv','map.png','summary.json'):assert (p/'legacy-study'/name).read_bytes()==(Path('evidence/study')/name).read_bytes(),name
ind=json.loads((p/'independent-results.json').read_text());actual=[]
for row in ind['checks']:
 if 'case' not in row:continue
 r=json.loads((p/'calibration'/row['case']/'case.json').read_text())
 for method,value in row['conditional_quadrature40'].items():
  lo,hi=r['reference'][method]['band'];inside=lo-1e-14<=value<=hi+1e-14;assert inside;(actual.append({'case':row['case'],'method':method,'cubature_mass_inside_actual_reference_band':inside}))
summary={'unchanged_legacy_modules_protocol':unchanged,'legacy_study_files_byte_identical':True,'all_conditional_cubature_masses_inside_actual_reference_bands':True,'comparisons':actual};(p/'regression-audit.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
