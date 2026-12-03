import csv,json,math,subprocess,sys
from decimal import Decimal as D
from pathlib import Path
assert Path('extra.csv').is_file()
for width,step,bound,after in [('.1','.1','.3','.4'),('7.62','.25','8.12','8.20')]:
 for cut in [math.nextafter(float(bound),-math.inf),float(bound),math.nextafter(float(bound),math.inf)]:
  r=json.load(open('extra.json'));r.update(window_m=float(width),window_step_m=float(step),exclusions_m=[[cut,float(after)]])
  Path('edge.json').write_text(json.dumps(r));subprocess.run([sys.executable,'-B','roadiri.py','edge.json','extra.csv','--output','edge-report.json'],check=True)
  report=json.load(open('edge-report.json'))['short_windows']; grid=[];v=D(0)
  while v+D(width)<=D(20): grid.append((v,v+D(width)));v+=D(step)
  valid=[(s,e) for s,e in grid if e<=D(str(cut)) or s>=D(after)];actual=report['paired'];print(width,repr(cut),'starts',len(grid),'exact',len(valid),'program',actual['complete_windows'],'first-event-end',actual['events'][0]['to_m']);assert all(report[s]['complete_windows']==len(valid) for s in ('left','right','paired'))
