"""Check both priorities by direct enumeration over labeled crews. Execute all public file flows."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from verify import HERE, run, save_rows
from wardrobe import csv_rows


def independent_oracle(base, target, existing):
    # Find distances via all simple paths, then enumerate complete feasible assignments.
    spec = target['inputs']['venue']
    edges = {a:[] for a in spec['places']}
    for a,b,s in spec['links']:
        edges[a].append((b,s))
    distance = {}
    def paths(a, here, seen, s):
        k = a,here
        distance[k] = min(distance.get(k,float('inf')),s)
        for b,dt in edges[here]:
            if b not in seen:
                paths(a,b,seen|{b},s+dt)
    for a in edges:
        paths(a,a,{a},0)
    owners = {(s['call'],s['duty']):n for n,t in enumerate(base['tracks']) for s in t}
    pending = [(j,d) for j in target['calls'] for d in j['duties']]
    options = {}
    number = 0
    def place(i, tails, moved, walk):
        nonlocal number
        if i==len(pending):
            if sum(j is not None for j in tails) == target['minimum']:
                number += 1
                options[moved] = min(options.get(moved,float('inf')),walk)
            return
        j,d = pending[i]
        for n,last in enumerate(tails):
            dt = distance.get((last['to'],j['from']),float('inf')) if last else 0
            if last and last['end'] + dt > j['start']:
                continue
            old_owner = owners.get((j['id'],d))
            tails[n] = j
            place(i+1,tails,moved+int(old_owner is not None and n!=old_owner),walk+dt)
            tails[n] = last
    place(0,[None]*existing,0,0)
    retained = min(options.items())
    travel = min(options.items(),key=lambda item:(item[1],item[0]))
    return retained,travel,number


def main():
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        old, calls = HERE/'demo/plan.json', HERE/'demo/calls.csv'
        closed, target = temp/'closed.json',temp/'target.json'
        subprocess.run([sys.executable,'-B',HERE/'demo/revision.py',closed],check=True)
        run('plan',closed,calls,target)
        read = lambda f: json.loads(f.read_text())
        base, candidate = read(old),read(target)
        keep, short, count = independent_oracle(base,candidate,4)
        print(f'All {count:,} feasible assignments to 4 labeled dressers: retain {keep}; walk {short} (moves, seconds).')
        assert keep == (2,51) and short == (3,0)
        for policy, result in [('retain',keep),('walk',short)]:
            file = temp/(policy+'.json')
            print(run('revise',old,target,file,'--priority',policy).strip())
            data = read(file)
            assert (data['moved'],data['walk'])==result
            refs = read(HERE/'demo/closed-handoff.json')
            if policy=='retain':
                assert refs==data
            selected = [s['slot'] for t in data['tracks'] for s in t]
            assert len(selected)==len(set(selected))==14
        # Target lost; both the changed-page notice and the actual full schedule reopen.
        target.unlink()
        file, notice, full = temp/'retain.json',temp/'notice.html',temp/'full.html'
        run('reopen',file,'--html',notice)
        run('reopen',file,'--full','--html',full)
        assert notice.read_bytes()==(HERE/'demo/closed-amendments.html').read_bytes()
        assert notice.read_text().count('<article>')==8
        assert full.read_text().count('<article>')==14 and full.read_text().count('<section>')==4
        text=notice.read_text()
        assert all(s in text for s in ['Release · To dresser 03','Take · From dresser 01','After Q03',
                                       'Carry via Port wing → Crossover → Starboard wing · 35s walk'])
        # Re-issue the numbered tracks as baseline; duties must keep prior issued owners.
        run('plan',closed,calls,target)
        run('revise',file,target,temp/'again.json')
        again=read(temp/'again.json')
        assert again['moved']==0 and again['tracks']==read(file)['tracks']
        run('reopen',temp/'again.json','--html',temp/'none.html')
        assert 'No dresser changes' in (temp/'none.html').read_text()
        # A change to another duty's ordinal position does not transfer its identity.
        rows=csv_rows(calls)
        rows[0]['duties']='|'.join(reversed(rows[0]['duties'].split('|')))
        changed=temp/'reordered.csv'
        save_rows(changed,rows)
        run('plan',closed,changed,target)
        run('revise',file,target,temp/'reorder.json')
        assert read(temp/'reorder.json')['moved']==0
        difference = run('diff',file,temp/'reorder.json')
        assert 'Release' not in difference and 'Take' not in difference
        run('reopen',temp/'reorder.json','--html',temp/'none.html')
        assert 'No dresser changes' in (temp/'none.html').read_text()
        # A remaining dancer can keep dresser 03 even if this leaves numbered positions unused.
        one = csv_rows(calls)[1]
        save_rows(changed,[one])
        run('plan',closed,changed,target)
        run('revise',old,target,temp/'shrink.json')
        d=read(temp/'shrink.json')
        assert d['minimum']==1 and d['moved']==0 and not d['tracks'][0] and not d['tracks'][1] and d['tracks'][2][0]['call']=='Q02'
        run('reopen',temp/'shrink.json','--full','--html',full)
        assert 'Dresser 03' in full.read_text()
        # A renamed duty leaves an unambiguous withdraw/add pair, not an inferred match.
        one['duties']='New uniform check'
        save_rows(changed,[one])
        run('plan',closed,changed,target)
        run('revise',temp/'shrink.json',target,temp/'rename.json')
        run('reopen',temp/'rename.json','--html',notice)
        assert 'Withdrawn duty' in notice.read_text() and 'Added duty' in notice.read_text()
        last=notice.read_bytes()
        bad=read(file)
        bad['moved']=0
        invalid=temp/'tampered.json'
        invalid.write_text(json.dumps(bad))
        print(run('reopen',invalid,'--html',notice,expect=2,contains='differs from its recomputed source').strip())
        assert notice.read_bytes()==last
        venue=read(closed)
        venue['show']='Another show'
        closed.write_text(json.dumps(venue))
        run('plan',closed,changed,target)
        original=file.read_bytes()
        print(run('revise',old,target,file,expect=2,contains='same show title').strip())
        assert file.read_bytes()==original
        print('PASS · orphaned receipt and full sheets, route-only change, unchanged second issue, reordered duties, retired crew numbers, renamed duty, tamper and output preservation.')


if __name__=='__main__':
    main()
