"""Freeze-independent CLI checks for the P13–P16 final review."""
import argparse
import csv
import itertools
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.optimize import brentq
from scipy.signal import periodogram

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('slot')
parser.add_argument('project',type=Path)
args=parser.parse_args()
project=args.project.resolve()


def cmd(script,*rest,stdin=None,limit=None):
    flags=['-X',f'int_max_str_digits={limit}'] if limit is not None else []
    return subprocess.run([sys.executable,'-B',*flags,script,*map(str,rest)],cwd=project,
                          input=stdin,capture_output=True,text=True,timeout=120)


def success(p):
    assert p.returncode==0, p.stderr
    return p.stdout


def p13(tmp):
    quantity=10**2200
    def fixed(sign):
        return {'id':str(sign),'from':'A','to':'A','lower':quantity,'upper':quantity,'cost':sign*quantity}
    f=tmp/'fixed.json'
    def save(arcs):
        f.write_text(json.dumps({'supplies':{'A':0},'arcs':arcs}))
    save([fixed(1)])
    cert=success(cmd('ship.py',f))
    want='1'+'0'*4400
    assert json.loads(cert,parse_int=str)['cost']==want
    money=json.loads(success(cmd('verify.py',f,'-','--details',stdin=cert)),parse_int=str)
    assert money['cost']==money['dual_bound']==money['ledger'][0]['dual_contribution']==want
    no=cmd('ship.py',f,limit=4300)
    save([fixed(1),fixed(-1)])
    cancel=success(cmd('ship.py',f,limit=4300))
    plain=success(cmd('verify.py',f,'-',stdin=cancel,limit=4300)).strip()
    no_details=cmd('verify.py',f,'-','--details',stdin=cancel,limit=4300)
    for p in (no,no_details):
        assert (p.returncode,p.stdout,'Traceback' in p.stderr)==(2,'',False)
    ledgers={}
    for sample in ('harbor','rebate'):
        path=project/'examples'/f'{sample}.json'
        network=json.loads(path.read_text())
        proof=json.loads(success(cmd('ship.py',path)))
        # Uniformly translating all potentials preserves reduced costs for balanced networks.
        deltas=[]
        for shift in (0,-23):
            proof['potential']={v:value+shift for v,value in proof['potential'].items()}
            audit=json.loads(success(cmd('verify.py',path,'-','--details',stdin=json.dumps(proof))))
            nodes={v:-p*network['supplies'][v] for v,p in proof['potential'].items()}
            assert {r['node']:r['dual_contribution'] for r in audit['node_ledger']}==nodes
            arc_terms=[]
            for a,row in zip(network['arcs'],audit['ledger']):
                red=a['cost']+proof['potential'][a['from']]-proof['potential'][a['to']]
                minimum=min(red*a['lower'],red*a['upper'])
                tag='fixed' if a['lower']==a['upper'] else 'either' if red==0 else 'lower' if red>0 else 'upper'
                assert (a['id'],red,minimum,tag,proof['flow'][a['id']]*a['cost'])==(row['arc'],row['reduced_cost'],row['dual_contribution'],row['bound_used'],row['line_cost'])
                arc_terms.append(minimum)
            n,e=sum(nodes.values()),sum(arc_terms)
            assert (n,e,n+e,0)==(audit['node_subtotal'],audit['arc_subtotal'],audit['cost'],audit['gap'])
            deltas.append({'nodes':n,'arcs':e,'cost':n+e})
        ledgers[sample]=deltas
    return {'product_digits':len(want),'verified_gap':money['gap'],'explicit_limit_certificate':[no.returncode,len(no.stdout)],'explicit_limit_details':[no_details.returncode,len(no_details.stdout)],'cancel_summary':plain,'ledgers_original_and_shifted':ledgers,'demo':success(cmd('demo.py')).strip().splitlines()[-1]}


def p14(tmp):
    spec='examples/faultline.json'
    comparisons={}
    for section,part in [(1,'upper'),(3,'lower')]:
        d=json.loads(success(cmd('quarry.py','compare',spec,'--section',section,'--part',part,'--json')))
        for c in d['candidates']:
            m=c['midi']
            diffs=np.diff(m)
            assert [max(m)-min(m),max(abs(diffs)),sum((diffs[:-1]*diffs[1:])<0)]==[c['span'],c['max_leap'],c['turns']]
            assert list(diffs)==c['signed_steps']
        comparisons[(section,part)]=d['candidates']
    measures={}
    for num,folder in [(6,'faultline'),(7,'faultline-07')]:
        take=tmp/f'take{num}'
        success(cmd('quarry.py','compose',spec,take,'--pick',num))
        checked=json.loads(success(cmd('quarry.py','verify',take)))
        assert all(p.read_bytes()==(project/'examples'/folder/p.name).read_bytes() for p in take.iterdir())
        score=json.loads((take/'score.json').read_text())
        with wave.open(str(take/'duet.wav')) as w:
            rate=w.getframerate()
            audio=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float)
        stems=[3*audio[:,0]-audio[:,1],3*audio[:,1]-audio[:,0]]
        per={(1,'upper'):[],(3,'lower'):[]}
        for n in score['notes']:
            factor=score['tempo_us']*rate/1e6/score['ppq']
            start=n['tick']*factor
            dur=n['duration']*factor
            signal=stems[n['part']=='lower'][round(start+.2*dur):round(start+.85*dur)]
            freq,power=periodogram(signal,rate,window='hann',nfft=32768)
            heard=round(69+12*np.log2(freq[power.argmax()]/440))
            assert heard==n['midi']
            key=(n['section'],n['part'])
            if key in per:
                per[key].append(heard)
        for key,heard in per.items():
            assert heard==comparisons[key][num-1]['midi']
        player=json.loads(success(cmd('evidence/external_midi.py',take/'duet.mid','/usr/share/sounds/sf2/TimGM6mb.sf2')))
        assert player['player_status']=='done' and player['peak']>0
        chosen=comparisons[(1,'upper')][num-1]
        measures[str(num)]={'recorded_notes':len(score['notes']),'midi_notes':checked['midi_notes'],'midi_player':player,
                            'span_maxleap_turns':[chosen[k] for k in ('span','max_leap','turns')],
                            'last_note':per[(1,'upper')][-1]}
    bad=cmd('quarry.py','compare',spec,'--section','0')
    assert bad.returncode==2
    return {'candidates_per_comparison':[len(c) for c in comparisons.values()],'takes':measures,'bad_section':bad.stderr.strip()}


def p15(tmp):
    source=project/'examples/river-ferry.csv'
    site_names=[r[0] for r in list(csv.reader(source.open()))[1:]]
    custom=tmp/'six.csv'
    custom.write_text('site,A,B,C,D,E,F\n杂读,a,b|c,?,c,∅,a\n',encoding='utf-8')
    records={}
    for path,tree,site in [(source,'T003',s) for s in site_names]+[(custom,'T105','杂读')]:
        r=json.loads(success(cmd('bough.py',path,'--tree',tree,'--site',site,'--limit',3,'-f','json')))
        nodes=[n['id'] for n in r['nodes']]
        opts=[]
        alpha=r['alphabet'] or [None]
        for n in r['nodes']:
            observed=n.get('observation','?')
            opts.append(alpha if observed=='?' else observed.split('|'))
        edges=[tuple(e['nodes']) for e in r['edges']]
        best=999
        winners=[]
        for vals in itertools.product(*opts):
            choice=dict(zip(nodes,vals))
            count=sum(choice[u]!=choice[v] for u,v in edges)
            if count<best:
                best,winners=count,[]
            if count==best:
                winners.append(choice)
        assert best==r['score']
        assert len(winners)==r['pattern_count']
        assert r['assignment_count']==(None if r['all_missing'] else len(winners))
        for node in r['nodes']:
            assert {w[node['id']] for w in winners}==set(node['possible_states'])
        for (u,v),edge in zip(edges,r['edges']):
            assert edge['changed_classes']==sum(w[u]!=w[v] for w in winners)
        for ex in r['examples']:
            ch=ex['states']
            assert ch in winners
            assert set(map(tuple,ex['changes']))=={(u,v) for u,v in edges if ch[u]!=ch[v]}
        records[site]=[best,r['assignment_count'],len(winners),len(r['examples'])]
    report=success(cmd('bough.py',source))
    assert all(x in report for x in ('「初|再」C','「?」B','「∅」D','「埠」A、B','「客」A、C','赢家 T006','赢家 T003'))
    bad=cmd('bough.py',source,'--tree','T999','--site','02 行人')
    assert bad.returncode==2
    return {'score_assignmentcount_patterns_examples':records,'report_matches_bundle':report==(project/'demo/river-ferry.txt').read_text(),'bad_tree':bad.stderr.strip()}


def p16(tmp):
    summary=json.loads((project/'evidence/phase-summary.json').read_text())
    entries=list(csv.DictReader((project/'evidence/phase-sweep.csv').open()))
    assert {(int(r['ix']),int(r['iy'])) for r in entries}==set(itertools.product(range(8),repeat=2))
    array_views={}
    # Independent geometric rasterizer: subdivide every original quadratic into
    # 128 straight chords, analytically project texel centres onto each chord,
    # independently count ray crossings, and quantize the resulting signed SDF.
    segments=[]
    ringdata=json.loads((project/'examples/keel.json').read_text())['contours']
    for ring in ringdata:
        start=complex(*ring[0][1:])
        p=start
        for op,*coords in ring[1:]:
            if op=='Q':
                c,q=complex(*coords[:2]),complex(*coords[2:])
                t=np.arange(129)/128
                pts=(1-t)**2*p+2*(1-t)*t*c+t*t*q
            else:
                q=complex(*coords) if op=='L' else start
                pts=[p,q]
            segments.extend((a,b) for a,b in zip(pts,pts[1:]) if a!=b)
            p=q
    a,b=np.array(segments).T
    ab=b-a
    rows=[]; centre_err=[]; tip_err=[]; window_err=[]
    for entry in entries:
        ix,iy=int(entry['ix']),int(entry['iy'])
        n=24
        x0,y0=-2+104*ix/(8*n),-1+104*iy/(8*n)
        scale=104/n
        xx=x0+(np.arange(n)+.5)*scale
        yy=y0+(n-.5-np.arange(n))*scale
        points=(xx[None,:]+1j*yy[:,None]).ravel()
        field=[]
        for z in np.array_split(points,12):
            disp=z[:,None]-a
            t=np.clip(np.real(disp*np.conj(ab))/abs(ab)**2,0,1)
            radius=np.min(abs(disp-t*ab),axis=1)
            active=(a.imag>z.imag[:,None])!=(b.imag>z.imag[:,None])
            crosses=a.real+(z.imag[:,None]-a.imag)*ab.real/np.where(ab.imag==0,1,ab.imag)
            inside=np.count_nonzero(active & (crosses>z.real[:,None]),axis=1)%2
            field.extend(np.where(inside,radius,-radius))
        tex=np.floor(np.clip(.5+np.array(field).reshape(n,n)/12,0,1)*255+.5)
        def decode(xs,ys):
            x,y=np.broadcast_arrays(xs,ys)
            coords=np.stack((n-.5-(y-y0)/scale,(x-x0)/scale-.5))
            return (map_coordinates(tex,coords,order=1,mode='nearest')/255-.5)*12
        center=decode([74],[16])[0]
        xs=np.r_[71.5,xx[(xx>71.5)&(xx<76.5)],76.5]
        ys=np.r_[13.5,yy[(yy>13.5)&(yy<18.5)],18.5]
        wind=decode(xs[None,:],ys[:,None]).min()
        tip_x=np.r_[45,xx[(xx>45)&(xx<59)],59]
        tip=96-brentq(lambda y:decode(tip_x,y).max(),85,102)
        centre_err.append(abs(center-float(entry['center_decode'])))
        window_err.append(abs(wind-float(entry['window_min'])))
        tip_err.append(abs(tip-float(entry['tip_retreat'])))
        rows.append((ix,iy,center<0,wind<0,tip))
        if (ix,iy) in {(0,0),(0,3),(4,7),(1,6),(4,3)}:
            array_views[ix,iy]=tex
    worst=max(max(centre_err),max(window_err),max(tip_err))
    assert worst<1e-8,worst
    cases={}
    for (ix,iy),independent in array_views.items():
        out=tmp/f'{ix}-{iy}'
        rec=json.loads(success(cmd('phase.py','--replay',ix,iy,'--out',out)))
        official=np.asarray(Image.open(out/'field.png')).astype(int)
        diff=official-independent.astype(int)
        same=bool(not np.any(diff))
        mismatches=[{'row':int(y),'col':int(x),'actual':int(official[y,x]),'chord_reference':int(independent[y,x])} for y,x in np.argwhere(diff)]
        success(cmd('contour.py','render',out/'field.json',out/'out.png','--size','144'))
        assert Image.open(out/'out.png').size==(144,144)
        for item in mismatches:
            wx=-2+(ix/8+item['col']+.5)*104/24
            wy=-1+(iy/8+24-item['row']-.5)*104/24
            z=complex(wx,wy)
            closest=1000.
            crossing_count=0
            for ring in ringdata:
                p=first=complex(*ring[0][1:])
                for op,*coords in ring[1:]:
                    if op=='Q':
                        c,q=complex(*coords[:2]),complex(*coords[2:])
                        t=np.arange(4097)/4096
                        pts=(1-t)**2*p+2*(1-t)*t*c+t*t*q
                    else:
                        q=complex(*coords) if op=='L' else first
                        pts=np.array([p,q])
                    A,B=pts[:-1],pts[1:]
                    use=A!=B
                    A,B=A[use],B[use]
                    if len(A):
                        delta=B-A
                        param=np.clip(((z-A)*delta.conj()).real/abs(delta)**2,0,1)
                        closest=min(closest,abs((z-A)-param*delta).min())
                        where=(A.imag>wy)!=(B.imag>wy)
                        crossing_count+=sum((A[where].real+((wy-A[where].imag)/delta[where].imag)* delta[where].real)>wx)
                    p=q
            code=255*(.5+(closest if crossing_count%2 else -closest)/12)
            item['fine_chords_4096']=int(np.floor(np.clip(code,0,255)+.5))
            item['unrounded_fine_code']=float(code)
        cases[f'{ix},{iy}']={'whole_texture_equal':same,'mismatches':mismatches,'center_open':rec['center_open'],'window_open':rec['window_open']}
    wrong=cmd('phase.py','--replay',8,1,'--out',tmp/'bad')
    assert wrong.returncode==2 and not (tmp/'bad').exists()
    counts=[sum(bool(r[2]) for r in rows),sum(bool(r[3]) for r in rows)]
    assert counts==[summary['center_open_count'],summary['window_open_count']]
    return {'phases':len(rows),'center_window_open':counts,'tip_range':[min(r[-1] for r in rows),max(r[-1] for r in rows)],
            'max_disagreement':[max(centre_err),max(window_err),max(tip_err)],'replays':cases,'invalid_phase_exit':wrong.returncode}


with tempfile.TemporaryDirectory(prefix='b2cf-final-check-') as temp:
    print(json.dumps(globals()[args.slot.lower()](Path(temp)),indent=2,ensure_ascii=False))
