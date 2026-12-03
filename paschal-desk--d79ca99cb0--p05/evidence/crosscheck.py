"""Independent full-range check; optional dev dependency: python-dateutil."""
import datetime
import json
import subprocess
from pathlib import Path
from dateutil.easter import EASTER_JULIAN, EASTER_ORTHODOX, EASTER_WESTERN, easter

base = Path(__file__).resolve().parent.parent
script = """
const desk=require('./calendar.js');
const rows=[];
for(const rule of ['julian','gregorian']){
  for(let year=rule==='julian'?532:1583;year<=4099;year++){
    const day=desk.easter(year,rule);
    rows.push([rule,year,day,desk.fromLabel(day.julian,'julian'),desk.fromLabel(day.gregorian,'gregorian')]);
  }
}
console.log(JSON.stringify(rows))
"""
rows=json.loads(subprocess.check_output(['node','-e',script],cwd=base))
orthodox_count=0
for rule, year, day, jdn1, jdn2 in rows:
    reference=easter(year,EASTER_JULIAN if rule=='julian' else EASTER_WESTERN)
    assert reference.isoformat()==day[rule],(rule,year,reference,day)
    native_greg=datetime.date.fromisoformat(day['gregorian'])
    assert day['weekday']=='sun' and native_greg.weekday()==6
    assert native_greg.toordinal()+1721425==day['jdn']==jdn1==jdn2
    if rule=='julian' and year>=1583:
        assert easter(year,EASTER_ORTHODOX).isoformat()==day['gregorian']
        orthodox_count+=1
print(f'{len(rows)} full-range Easter dates, weekdays, JDNs and round trips matched; '
      f'{orthodox_count} Julian Easters independently converted to Gregorian.')
