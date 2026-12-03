import csv,json,math
from pathlib import Path
from roadiri import analyze
raw=Path('extra.csv');cfg=Path('extra.json')
with raw.open('w') as f:
 w=csv.writer(f);w.writerow(['distance','left','right']);w.writerows((i*.25,math.sin(i*.4),math.sin(i*.4)) for i in range(81))
base={'distance_unit':'m','elevation_unit':'m','sample_step_m':.25,'segment_edges_m':[0,20],'window_m':.1,'window_step_m':.1,'event_threshold_m_per_km':1e-7,'exclusions_m':[[.3,.4]]};cfg.write_text(json.dumps(base));r=analyze(cfg,[raw])[0];s=r['short_windows']['paired'];print('decimal-exclusion-count',s['complete_windows'],'expected 199');print('events',[(e['from_m'],e['to_m'],e['window_count']) for e in s['events']]);print('0.2+.1',repr(.2+.1))
