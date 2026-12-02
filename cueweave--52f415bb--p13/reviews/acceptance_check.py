"""Independent acceptance check. Run with the project directory as the only argument."""
from array import array
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

project = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(project))
from cueweave import rehearse  # Only the system under test is imported.

TICKS = 12
def beat(tick):
    return str(Fraction(tick, TICKS))

def tick(beat_):
    result = Fraction(beat_) * TICKS
    assert result.denominator == 1
    return int(result)

def oracle(lengths, starts, gates, rows, end):
    """Visit each tick. Discover a downbeat by walking one tick at a time."""
    source, origin, plan, later = 'A', 0, None, None
    expected = [(0, 'enter', 0, 'A')]
    events = defaultdict(list)
    for rid, (at, target) in enumerate(rows, 1):
        events[at].append((at, rid, target))
    def apply(command):
        nonlocal later, plan
        then, rid, target = command
        if plan and plan[4] == 'locked':
            if later is not None:
                expected.append((now,'superseded_deferred', later[1],rid))
            expected.append((now,'deferred',rid,target,plan[0]))
            later = command
        elif plan and plan[1] == target:
            expected.append((now,'already_planned',rid,target,plan[0]))
        else:
            if plan:
                expected.append((now,'cancelled',plan[0],rid))
                plan = None
            exits = gates.get(source,{}).get(target,[])
            if source == target:
                expected.append((now,'current',rid,target))
            elif not exits:
                expected.append((now,'no_route',rid,source,target))
            else:
                due = now + starts[target]
                while (due-origin) % lengths[source] not in exits:
                    due += 1
                plan = [rid, target, due-starts[target], due, 'waiting']
                expected.append((now,'plan',rid,source,target,plan[2],due,due-then,(due-origin)%lengths[source]))
    for now in range(end):
        replay = []
        if plan and plan[4] == 'locked' and plan[3] == now:
            rid, source = plan[:2]
            origin, plan = now, None
            expected.append((now,'enter',rid,source))
            if later:
                replay = [later]
                expected.append((now,'resume', later[1],later[2]))
                later = None
        for command in replay:
            apply(command)
        for command in events[now]:
            expected.append((now, 'request', command[1], command[2]))
            apply(command)
        if plan and plan[4] == 'waiting' and plan[2] == now:
            expected.append((now,'lock',plan[0],plan[1]))
            if plan[3] == now:
                rid, source = plan[:2]
                origin, plan = now, None
                expected.append((now,'enter',rid,source))
            else:
                plan[4] = 'locked'
    return expected, plan, later

def log_tuple(e):
    kind = e['kind']
    fields = {
        'enter':('section',), 'request':('target',), 'resume':('target',),
        'current':('section',), 'no_route':('source','target'), 'lock':('target',),
        'already_planned':('target','under'), 'cancelled':('by',), 'superseded_deferred':('by',),
        'deferred':('target','after'), 'plan':('source','target','start','enter','latency','gate'),
    }[kind]
    return (tick(e['at']), kind, e['request'], *(tick(e[k]) if k in ('start','enter','latency','gate') else e[k] for k in fields))

def check_schedules():
    counts = Counter()
    for seed in (101,211,307,401):
        rng = random.Random(seed)
        for case in range(150):
            names = ['A','B','C','D']
            lengths = {n:rng.randrange(3,36) for n in names}
            starts = {n:rng.choice([0,1,3,6,11,17,43]) for n in names}
            gates = {a:{b:rng.sample(range(lengths[a]),rng.randint(1,min(3,lengths[a])))
                       for b in names if a != b and rng.random() < .8} for a in names}
            sections = {n:{'length':beat(lengths[n]),'pickup':beat(starts[n]),'notes':[]} for n in names}
            score = dict(title='Prop',start='A',bpm=137,sections=sections,
                         routes={a:{b:[beat(g) for g in gs] for b,gs in bs.items()} for a,bs in gates.items()})
            end = rng.randint(3,120)
            rows = [(at,rng.choice(names)) for at in sorted(rng.randrange(end) for _ in range(rng.randint(0,55)))]
            trace = {'end':beat(end),'requests':[[beat(at),n] for at,n in rows]}
            expected, plan, later = oracle(lengths,starts,gates,rows,end)
            out = rehearse(score,trace)
            assert [log_tuple(e) for e in out['log']] == expected, (seed,case,score,trace)
            p = out['pending']
            actual = [p['request'],p['target'],tick(p['start']),tick(p['enter']),p['phase']] if p else None
            assert actual == plan
            d = out['deferred']
            assert ((tick(d[0]),d[1],d[2]) if d else None) == later
            counts['cases'] += 1
            counts.update(e[1] for e in expected)
            counts['pending_'+(p['phase'] if p else 'none')] += 1
    print('tick_oracle',dict(sorted(counts.items())))

def run_cli(score, trace, dest):
    return subprocess.run([sys.executable,'-B',str(project/'cueweave.py'),str(score),str(trace),str(dest)],
                          capture_output=True, text=True, timeout=60)
def read_pcm(path):
    with wave.open(str(path),'rb') as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate()) == (1,2,16000)
        raw = array('h', w.readframes(w.getnframes()))
        assert len(raw) == w.getnframes()
    if sys.byteorder != 'little':
        raw.byteswap()
    return raw
def fingerprints(path):
    return {p.name:sha256(p.read_bytes()).hexdigest() for p in path.iterdir()}

def check_exports(work):
    clips = {}
    for name in ('early','late','rush'):
        saved = project/'demo'/name
        first = work/name
        second = work/(name+'-again')
        for source,dest in [(saved,first),(first,second)]:
            run = run_cli(source/'score.json',source/'requests.json',dest)
            assert run.returncode == 0, run.stderr
        fp = fingerprints(saved)
        assert len(fp) == 6 and fp == fingerprints(first) == fingerprints(second)
        decision = json.loads((second/'decisions.json').read_text())
        entries = [(str(e['at']),e['section']) for e in decision['log'] if e['kind']=='enter']
        pcm = read_pcm(second/'preview.wav')
        stats = json.loads((second/'audio.json').read_text())
        assert stats['peak_pcm'] == max(map(abs,pcm)) and stats['frames'] == len(pcm)
        decoded = subprocess.run(['ffmpeg','-v','error','-i',str(second/'preview.wav'),'-f','s16le','-'],
                                 capture_output=True, check=True)
        assert len(decoded.stdout) == len(pcm)*2
        clips[name] = pcm
        print('reopened',name,entries,len(pcm),'peak',stats['peak_pcm'],'sha256='+fp['preview.wav'])
    first_delta = next(i for i,(a,b) in enumerate(zip(clips['early'],clips['late'])) if a != b)
    assert first_delta in range(20000,20003)
    print('first_difference_early_late',first_delta)
    # Crafted three-section rehearsal: a silent interval, incoming pickup over held source,
    # a body clipped at exit, phase reset, a zero-pickup change, and a partial last bar.
    score = dict(title='外部刻度',bpm=137,start='A',sections={
        'A':dict(length=2,pickup=0,notes=[['1/4','7/4',57,'bass',75]]),
        'B':dict(length='7/6',pickup='2/3',notes=[['-1/3','1/6',76,'bell',80],[0,1,69,'reed',80]]),
        'C':dict(length=1,pickup=0,notes=[['1/12','1/4',62,'knock',90]])},
        routes={'A':{'B':['3/2']},'B':{'C':['1/2']}})
    sp, rp = work/'score.json',work/'requests.json'
    sp.write_text(json.dumps(score))
    rp.write_text(json.dumps({'end':'8/3','requests':[['5/6','B'],[1,'D']]}))
    dest = work/'lab'
    bad = run_cli(sp,rp,dest)
    assert bad.returncode == 2 and 'request 2' in bad.stderr and not dest.exists()
    rp.write_text(json.dumps({'end':'8/3','requests':[['5/6','B'],[1,'C']]}))
    run = run_cli(sp,rp,dest)
    assert run.returncode == 0, run.stderr
    original = fingerprints(dest)
    exists = run_cli(sp,rp,dest)
    assert exists.returncode == 2 and original == fingerprints(dest)
    print('rejected_then_retried',bad.stderr.strip(),exists.returncode)
    expected = [('A','body',0,1,'1/4','3/2'),('B','pickup',1,1,'7/6','4/3'),
                ('B','body',1,2,'3/2','2'),('C','body',2,1,'25/12','7/3')]
    with (dest/'notes.csv').open() as f:
        notes = list(csv.DictReader(f))
    records = [(n['section'],n['role'],int(n['request']),int(n['note']),n['at'],n['end']) for n in notes]
    assert records == expected, records
    frames = lambda v: round(Fraction(v)*960000/137)
    for n in notes:
        assert int(n['first_frame'])==frames(n['at']) and int(n['stop_frame'])==frames(n['end'])
    pcm = read_pcm(dest/'preview.wav')
    # Re-render A without the pickup tone, and compare PCM to locate the mixed overlap.
    assert original['preview.wav']
    score['sections']['B']['notes'][0][-1]=1
    sp.write_text(json.dumps(score))
    quiet = work/'quiet'
    assert run_cli(sp,rp,quiet).returncode == 0
    softer=read_pcm(quiet/'preview.wav')
    diffs=[i for i,(x,y) in enumerate(zip(pcm,softer)) if x!=y]
    assert diffs and (diffs[0],diffs[-1])==(frames('7/6')+1, frames('4/3')-2)
    assert all(x == 0 for x in pcm[:frames('1/4')]) and max(map(abs,pcm[frames('1/4'):frames('3/2')]))>1000
    assert max(map(abs,pcm[frames('3/2'):frames(2)]))>1000 and all(x==0 for x in pcm[frames(2):frames('25/12')])
    assert max(map(abs,pcm[frames('25/12'):frames('7/3')]))>1000 and all(x==0 for x in pcm[frames('7/3'):])
    assert len(pcm)==frames('8/3')
    print('calibration',records,'overlap_difference_range',diffs[0],diffs[-1],'frames',len(pcm))
def check_cutoffs():
    score = json.loads((project/'examples/platform.json').read_text())
    results = []
    threshold = Fraction(5,2)
    for offset in (-1,0,1):
        request = threshold+Fraction(offset,960)
        result = rehearse(score,{'end':10,'requests':[[str(request),'approach']]})
        arrival = next(e['at'] for e in result['log'] if e['kind']=='enter' and e['request']==1)
        pickup = min(n['at'] for n in result['notes'] if n['role']=='pickup')
        assert pickup >= request and arrival == (4 if offset <= 0 else 8)
        results.append((str(request),str(pickup),str(arrival)))
    for offset in (-1,0,1):
        withdrawal = threshold+Fraction(offset,960)
        result = rehearse(score,{'end':'7/2','requests':[[1,'approach'],[str(withdrawal),'platform']]})
        pickup = [n for n in result['notes'] if n['role']=='pickup']
        assert (not pickup and not result['pending'] and not result['deferred']) if offset<=0 else (
            pickup and result['pending']['phase']=='locked' and result['deferred'][1]==2)
    print('cutoffs',results,'withdrawal checks=3')

if __name__ == '__main__':
    check_cutoffs()
    check_schedules()
    with TemporaryDirectory(prefix='acceptance-') as tmp:
        check_exports(Path(tmp))
