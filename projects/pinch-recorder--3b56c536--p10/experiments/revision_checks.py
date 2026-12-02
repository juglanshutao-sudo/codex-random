"""Post-review bundle and signed-land regression trials (offline)."""
import csv
import json
import os
import struct
import subprocess
import sys
import tempfile
import wave
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
from unittest.mock import patch

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from bundle import publish


def run(source, out, *args, ok=True):
    c=[sys.executable,'-B',str(root/'pinch.py'),str(source),'--out',str(out),*args]
    r=subprocess.run(c,capture_output=True,text=True)
    assert r.returncode==(0 if ok else 2),(c,r.stderr)
    return r


def verify(tmp):
    checked=[]
    exp=root/'examples/graphite-pulse.wav'
    out=tmp/'bundle'
    run(exp,out)
    names=['proof.svg','report.json','sectors.csv','microscope.svg']
    before={n:(out/n).read_bytes() for n in names}
    # Real preflight failure in fixture recorded by independent reviewer.
    (out/'report.json').unlink(); (out/'report.json').mkdir()
    assert 'regular file' in run(exp,out,'--fixed','110',ok=False).stderr
    assert all((out/n).read_bytes()==v for n,v in before.items() if n!='report.json')
    assert (out/'report.json').is_dir()
    (out/'report.json').rmdir(); (out/'report.json').write_bytes(before['report.json'])
    # Fail exactly once after an existing file replacement and a newly created output.
    real=os.replace
    def inject(src,dst):
        if Path(dst)==out/'sectors.csv' and Path(src).parent.name!='previous':
            raise OSError("injected rename failure")
        real(src,dst)
    with patch('bundle.os.replace',inject):
        try:
            publish(out,{'proof.svg':'NEW','new-file':'NEW','sectors.csv':'NEW'})
            raise AssertionError('failure injection never fired')
        except OSError as exc:
            assert str(exc)=='injected rename failure'
    assert all((out/n).read_bytes()==v for n,v in before.items())
    assert sorted(p.name for p in out.iterdir())==sorted(names)
    checked.append(dict(case='obstructed destination and interrupted replacement',surviving_files=names,removed_new=True,staging_leaks=0))
    # Competing CLI writers publish only complete serialized generations.
    other=tmp/'other'
    run(exp,other,'--fixed','110','--inspect-at','4')
    after={n:(other/n).read_bytes() for n in names}
    base=[sys.executable,'-B',str(root/'pinch.py'),str(exp),'--out',str(out)]
    jobs=[subprocess.Popen(base+extra,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for extra in ([],['--fixed','110','--inspect-at','4'],[])]
    for p in jobs:
        _,err=p.communicate()
        assert p.returncode==0,err
    group={n:(out/n).read_bytes() for n in names}
    assert group==before or group==after
    checked.append(dict(case='concurrent reruns',writers=3,coherent_files=len(group)))
    # Separate-clock oracle: enumerate *all* sample boundary fractions and signed extrema.
    vals=[((i*4729+911)%60001)-30000 for i in range(151)]
    source=tmp/'awkward.wav'
    with wave.open(str(source),'wb') as w:
        w.setparams((1,2,37,0,'NONE','PCM'))
        w.writeframes(struct.pack('<151h',*vals))
    trace=tmp/'trace';rpm=F(101,3);rate=37
    for cue,neighbor,k in [('0','auto',0),('2','previous',0),('1/2','next',0),('4','previous',1)]:
        run(source,trace,'--rpm',str(rpm),'--sectors','7','--inspect-at',cue,'--neighbor',neighbor)
        report=json.loads((trace/'report.json').read_text())
        sel=report['inspection']
        assert sel['outer_turn']==k and sel['cue']['source_time_s']==float(F(cue))
        sector=sel['sector']
        period=F(60,rpm)
        f0=F(sector,7);f1=min(F(sector+1,7),F(len(vals),rate)/period-(k+1))
        edges={f0,f1}
        for turn in (k,k+1):
            for i in range(len(vals)+1):
                f=F(i,rate)/period-turn
                if f0<f<f1:
                    edges.add(f)
        edges=sorted(edges)
        assert len(edges)-1==sel['simultaneous_frame_intervals']
        values={}
        for policy,g in report['layouts'].items():
            lands=[]
            for lo,hi in zip(edges,edges[1:]):
                mid=(lo+hi)/2
                a,b=[int((t+mid)*period*rate) for t in (k,k+1)]
                for f in (lo,hi):
                    r0=g['start_radii_um'][k]-float(f)*g['pitches_um'][k]
                    r1=g['start_radii_um'][k+1]-float(f)*g['pitches_um'][k+1]
                    lands.append(r0-r1-18+58*(vals[a]-vals[b])/32768)
            value=sel['layouts'][policy]
            assert abs(min(lands)-value['minimum_signed_land_um'])<1e-9
            assert value['minimum_signed_land_um']>=value['certified_land_um']-1e-9
            values[policy]=round(min(lands),7)
        assert ET.parse(trace/'microscope.svg').getroot().tag.endswith('svg')
        checked.append(dict(case='independent signed extrema',cue=cue,neighbor=neighbor,intervals=len(edges)-1,minimum_um=values))
    for cue,neighbor in [('0','previous'),('4','next'),('151/37','auto'),('-1','auto')]:
        run(source,trace,'--inspect-at',cue,'--neighbor',neighbor,'--rpm',str(rpm),ok=False)
    checked.append(dict(case='rejected unavailable cue or neighbor',cases=4))
    run(exp,trace,'--inspect-at','19.8','--neighbor','next')
    s=json.loads((trace/'report.json').read_text())['inspection']
    checked.append(dict(case='Graphite pulse source cue',selection=s))
    return checked

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:
        print(json.dumps(verify(Path(t)),indent=2))
