from common import *
import os
src,d=setup('12');cli=src/'choir.py';print('work',d)
def c(*a,code=0):return run(cli,*a,code=code)
def row(person,zone,start,end):return dict(person=person,zone=zone,start=start,end=end)
data={'quorum':2,'min_minutes':30,'display_zone':'Pacific/Chatham','availability':[
row('Maya','Asia/Kathmandu','2026-12-01T11:45','2026-12-01T12:15'),row('Maya','Asia/Kathmandu','2026-12-01T12:15','2026-12-01T12:45'),row('Otto','Australia/Eucla','2026-12-01T14:45','2026-12-01T15:15'),row('Léa','Pacific/Chatham','2026-12-01T20:15','2026-12-01T20:45'),row('Later','UTC','2026-12-01T08:00','2026-12-01T08:20')]}
f=writej(d/'schedule.json',data);out=d/'report.json';out.write_text('previous report');c(f,'-o',out,'--format','json');r=json.loads(out.read_text());print('fixed',r['fixed_windows'],'relay',r['quorum_windows']);assert [x['members'] for x in r['fixed_windows']]==[['Maya','Otto'],['Léa','Maya']];assert [x['seconds'] for x in r['fixed_windows']]==[1800,1800];assert [x['seconds'] for x in r['quorum_windows']]==[3600];assert any(x['count']==0 and x['seconds']==3600 for x in r['segments']);assert all(x['start'].endswith('+13:45') for x in r['segments'])
print('text',c(f).stdout.strip().splitlines()[3:5]);h=sh(out);saved=sh(f);alias=d/'schedule-alias';os.link(f,alias);print('samefile',c(f,'-o',alias,code=2).stderr.strip());assert sh(f)==saved
gap={'quorum':1,'min_minutes':1,'display_zone':'UTC','availability':[row('Island rehearsal','Pacific/Apia','2011-12-30T09:00','2011-12-30T10:00')]};g=writej(d/'skipped.json',gap);print('skipped day',c(g,'-o',out,code=2).stderr.strip());assert h==sh(out)
empty=writej(d/'empty.json',{**data,'availability':[]});v=json.loads(c(empty,'--format','json').stdout);assert not v['segments'] and not v['fixed_windows'];print('empty accepted')
a=json.loads(c(src/'examples/fall.json','--format','json').stdout);print('fall fixed seconds', [v['seconds'] for v in a['fixed_windows']], 'relay',[v['seconds'] for v in a['quorum_windows']]);assert [v['seconds'] for v in a['fixed_windows']]==[4500,4500] and [v['seconds'] for v in a['quorum_windows']]==[9000]
from datetime import datetime,timezone,timedelta
from zoneinfo import ZoneInfo
import random,re
def local_record(p,z,first,s,e):
    r={'person':p,'zone':z}
    for key,t in [('start',s),('end',e)]:
        x=(first+timedelta(minutes=t)).astimezone(ZoneInfo(z))
        r[key]=x.strftime('%Y-%m-%dT%H:%M');r[key+'_fold']=x.fold
    return r
# Direct enumeration of every pair of minute boundaries; no event sweep or maximal frontier.
def oracle(grid,q,m):
    found=[{},{}]
    for s in range(len(grid)):
        for e in range(s+m,len(grid)+1):
            span=grid[s:e];roster=set.intersection(*span)
            if len(roster)>=q: found[0][s,e]=sorted(roster)
            if min(map(len,span))>=q: found[1][s,e]=None
    return [{(s,e):r for (s,e),r in found[k].items() if not any(a<=s and e<=b and (s,e)!=(a,b) for a,b in found[k])} for k in (0,1)]
def view(rep,first):
    return [{(int((datetime.fromisoformat(v['start'])-first).total_seconds()//60),int((datetime.fromisoformat(v['end'])-first).total_seconds()//60)):v.get('members') for v in rep[k]} for k in ['fixed_windows','quorum_windows']]
rng=random.Random(74791)
first=datetime(2026,11,1,5,45,tzinfo=timezone.utc)
for i in range(18):
    n=96 if i==17 else rng.randrange(2,8);length=42 if i==17 else 17;grid=[set() for k in range(length)];q=59 if n==96 else rng.randrange(1,n+2);mini=3 if n==96 else rng.randrange(1,6);rows=[]
    for j in range(n):
        member=f'Voice {j:03d}';z=['America/New_York','Pacific/Chatham','Asia/Kathmandu','America/St_Johns'][j%4]
        for k in range(rng.randrange(1,4)):
            s,e=sorted(rng.sample(range(length+1),2))
            rows.append(local_record(member,z,first,s,e))
            for cell in grid[s:e]:cell.add(member)
    inp=writej(d/'random.json',dict(quorum=q,min_minutes=mini,display_zone='America/New_York',availability=rows))
    full=json.loads(c(inp,'--format','json').stdout);compact=json.loads(c(inp,'--windows-only','--format','json').stdout)
    assert compact=={k:v for k,v in full.items() if k!='segments'};assert view(full,first)==oracle(grid,q,mini)
    for seg in full['segments']:
        s,e=[int((datetime.fromisoformat(seg[k])-first).total_seconds()//60) for k in ['start','end']]
        assert seg['count']==len(seg['members']) and all(t==set(seg['members']) for t in grid[s:e])
print('independent exhaustive 18 draws, 96-person draw',len(rows),'input intervals; fixed/relay counts',list(map(len,view(full,first))))
def events(path):
    raw=path.read_bytes();physical=raw.split(b'\r\n');assert raw.endswith(b'\r\n') and b'\n' not in raw.replace(b'\r\n',b'') and all(len(s)<=75 for s in physical)
    lines=re.sub(b'\r\n[ \t]',b'',raw).decode().split('\r\n');assert lines[0]=='BEGIN:VCALENDAR' and lines[-2]=='END:VCALENDAR';out=[]
    for line in lines:
        if line=='BEGIN:VEVENT':record={}
        elif line=='END:VEVENT':
            for k in ('DTSTART','DTEND','DTSTAMP'):
                record[k]=datetime.strptime(record[k],'%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
            record['members']=re.sub(r'\\([nN,;\\])',lambda m: '\n' if m[1].lower()=='n' else m[1],record['DESCRIPTION']).splitlines()[1:]
            out.append(record)
        elif ':' in line and line.split(':',1)[0] in ['UID','DTSTAMP','DTSTART','DTEND','DESCRIPTION','SUMMARY']:
            k,v=line.split(':',1);assert k not in record;record[k]=v
    return out
# Lord Howe advances 30 minutes; all selected events cross or touch the transition.
first=datetime(2026,10,3,15,10,tzinfo=timezone.utc);zone='Australia/Lord_Howe'
name='管弦組'*17+',;\\乙'; schedule=[(name,0,55),('入场',0,26),('次位',22,55),('短期',30,40)]
dd=writej(d/'half-hour.json',dict(quorum=2,min_minutes=15,display_zone=zone,availability=[local_record(p,zone,first,s,e) for p,s,e in schedule]))
short=json.loads(c(dd,'--format','json','--windows-only').stdout);print('half-hour fixed/relay counts',list(map(len,view(short,first))))
check_grid=[{p for p,s,e in schedule if s<=t<e} for t in range(55)]
assert view(short,first)==oracle(check_grid,2,15)
for kind,key in [('fixed','fixed_windows'),('relay','quorum_windows')]:
    for i,w in enumerate(short[key],1):
        fout=d/f'{kind}{i}.ics';selection=kind+':'+str(i);c(dd,'--calendar',selection,'-o',fout);ev=events(fout)
        assert ev[0]['DTSTART']==datetime.fromisoformat(w['start']) and ev[-1]['DTEND']==datetime.fromisoformat(w['end'])
        assert all(l['DTEND']==r['DTSTART'] for l,r in zip(ev,ev[1:])); uid=[v['UID'] for v in ev];assert len(set(uid))==len(uid)
        c(dd,'--calendar',selection,'-o',fout);assert uid==[v['UID'] for v in events(fout)]
        if kind=='fixed':assert len(ev)==1 and ev[0]['members']==w['members']
        for e in ev:
            s,t=[int((e[k]-first).total_seconds()//60) for k in ('DTSTART','DTEND')]
            assert t>s and all(set(e['members'])<=g for g in check_grid[s:t])
            if kind=='relay': assert len(e['members'])==2
        print('calendar',selection,[(v['DTSTART'].strftime('%H:%M'),v['DTEND'].strftime('%H:%M'),len(v['members'])) for v in ev])
h=sh(fout);saved=sh(dd)
for args in [(dd,'--calendar','relay:99','-o',fout),(g,'--calendar','fixed:1','-o',fout),(dd,'--windows-only','--calendar','relay:1','-o',fout),(dd,'--calendar','fixed:1','-o',dd)]:
    print('negative',c(*args,code=2).stderr.strip().splitlines()[-1]);assert sh(fout)==h and sh(dd)==saved
large=base/'large12.json';full=json.loads(c(large,'--format','json').stdout);compact=json.loads(c(large,'--format','json','--windows-only').stdout);assert len(full['participants'])==96 and compact=={k:v for k,v in full.items() if k!='segments'}
for selection,key in [('fixed:14','fixed_windows'),('relay:23','quorum_windows')]:
    i=int(selection.split(':')[1])-1;w=full[key][i];out=d/'large-event.ics';c(large,'--calendar',selection,'-o',out);ev=events(out)
    assert ev[0]['DTSTART']==datetime.fromisoformat(w['start']) and ev[-1]['DTEND']==datetime.fromisoformat(w['end'])
    assert all(l['DTEND']==r['DTSTART'] for l,r in zip(ev,ev[1:]))
    for e in ev:
        tests=[t for t in full['segments'] if datetime.fromisoformat(t['start'])<e['DTEND'] and datetime.fromisoformat(t['end'])>e['DTSTART']]
        assert tests and all(set(e['members'])<=set(t['members']) for t in tests)
        if key=='fixed_windows':assert e['members']==w['members']
        else:assert len(e['members'])==60
    print('96-person calendar',selection,len(ev),sum(int((r['DTEND']-r['DTSTART']).total_seconds()) for r in ev))
fall=src/'examples/fall.json'
for s,expected in [('fixed:2',[('05:30','06:45',['Ana','Chen'])]),('relay:1',[('04:30','05:45',['Ana','Bea']),('05:45','06:45',['Ana','Chen']),('06:45','07:00',['Chen','Dee'])])]:
    out=d/'back.ics';c(fall,'--calendar',s,'-o',out)
    got=[(r['DTSTART'].strftime('%H:%M'),r['DTEND'].strftime('%H:%M'),r['members']) for r in events(out)]
    assert got==expected;print('fold',s,got)
