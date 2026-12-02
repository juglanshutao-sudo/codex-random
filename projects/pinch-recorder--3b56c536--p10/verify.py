"""Offline first-pass verifier; emits raw results for each deterministic trial."""
import csv
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import wave
import xml.etree.ElementTree as ET
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from groove import Settings, build, load_pcm

ROOT=Path(__file__).parent.resolve()
results=[]
def check(name, **data):
    results.append({'trial':name,**data})
def approx(a,b):
    assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-8),(a,b)

def invoke(args,ok=True):
    r=subprocess.run([sys.executable,'-B',str(ROOT/'pinch.py'),*map(str,args)],capture_output=True,text=True)
    assert r.returncode==(0 if ok else 2),(r.returncode,r.stderr)
    return r

def independent(report,rows,pcm,scale):
    """Derive radii from CSV phase and exported radii. Probe raw PCM at interior points."""
    worst=0; count=0; rate=report['rate']
    step=60*rate/float(Fraction(report['settings']['rpm']))
    for row in rows:
        a,b=map(int,(row['outer_turn'],row['inner_turn']))
        f0,f1=map(float,(row['phase_start'],row['phase_end']))
        for name,g in report['layouts'].items():
            # Recover slope from start/end radii independently, including the partial last turn.
            radii=g['start_radii_um']+[g['end_radius_um']]
            def center(k,f):
                fraction=min(1,report['turns']-k)
                return radii[k]+(radii[k+1]-radii[k])*f/fraction
            sep=min(center(a,f)-center(b,f) for f in [f0,f1])
            w=sum(float(row[z+'_half_um']) for z in ['inner','outer'])
            land=float(row[name+'_land_um'])
            approx(sep-w,land)
            for j in range(9):
                f=f0+(f1-f0)*(j+.5)/9
                i=int((a+f)*step); h=int((b+f)*step)
                actual=center(a,f)-center(b,f)-2*report['settings']['half_width']+scale*(pcm[i]-pcm[h])/report['full_scale']
                assert actual >= land-1e-7,(actual,land)
                count+=1
            worst=max(worst,abs(sep-w-land))
    return count,worst

def main(tmp):
    cfg=Settings(sectors=8,rpm=Fraction(41),outer=5000)
    for rpm in [Fraction(41),Fraction(100,3)]:
        for amp in [0,-16384]:
            case=replace(cfg,rpm=rpm)
            report,bins,rows=build([amp]*187,37,32768,case)
            ref=case.fixed-2*(case.half_width+case.scale*abs(amp)/32768)
            for r in rows:
                approx(r['fixed_land_um'],ref)
            # Evaluate every sample-held interval by explicit intersection.
            seen=set(); spt=Fraction(60*37)/rpm
            for cell in bins:
                lo=(cell['turn']+Fraction(cell['sector'],case.sectors))*spt
                hi=min((cell['turn']+Fraction(cell['sector']+1,case.sectors))*spt,Fraction(187))
                oracle={i for i in range(187) if i < hi and i+1 > lo}
                actual=set(range(cell['frame_start'],cell['frame_stop']))
                assert oracle==actual
                seen|=actual
            assert len(seen)==187
            check('analytic/coverage',rpm=str(rpm),amplitude=amp,fixed_land_um=ref,turns=report['turns'],paired=len(rows))
    impulse=[0]*38;impulse[17]=32767
    trial=replace(cfg,rpm=Fraction(60),sectors=5)
    report,_,rows=build(impulse,10,32768,trial)
    affected=[(r['outer_turn'],r['sector']) for r in rows if r['outer_peak'] or r['inner_peak']]
    assert affected==[(0,3),(1,3)],affected
    check('isolated impulse',affected=affected,turns=report['turns'])
    narrow=replace(trial,pmax=40,band=80)
    report,_,rows=build([16384]*38,10,32768,narrow)
    g=report['layouts']['adaptive']
    assert g['deficit_cells']==len(rows) and g['band_shortfall_um']>0
    check('insufficient maximum and radial band',below=g['deficit_cells'],shortfall_um=g['band_shortfall_um'],min_land=g['minimum_land_um'])
    more=replace(trial,fixed=40)
    report,_,rows=build([16384]*38,10,32768,more)
    a,b=report['layouts']['adaptive'],report['layouts']['fixed']
    assert a['used_um']>b['used_um'] and a['deficit_cells']==0
    check('adaptive can use more band',adaptive_um=a['used_um'],fixed_um=b['used_um'])
    stagger=[-16384,0]+[0]*8+[0,16384]+[0]*8
    _,_,rows=build(stagger,10,32768,trial)
    theoretical=rows[0]['fixed_land_um']
    signed=min(trial.fixed-2*trial.half_width+trial.scale*(stagger[i]-stagger[i+10])/32768 for i in range(2))
    approx(signed-theoretical,trial.scale*.5)
    check('separate peak times',certified_um=theoretical,signed_sample_min_um=signed)
    for width in [1,2,3,4]:
        p=tmp/f"depth{width}.wav"
        f=2**(8*width-1);target=[-f,-1,0,f-1]
        with wave.open(str(p),'wb') as w:
            w.setparams((1,width,37,0,'NONE','PCM'))
            w.writeframes(b''.join((v+(128 if width==1 else 0)).to_bytes(width,'little',signed=width!=1) for v in target))
        observed,rate,scale=load_pcm(p)
        assert list(observed)==target and scale==f and rate==37
        check('PCM decoder',bits=width*8,decoded=list(observed))
    source=ROOT/'examples/graphite-pulse.wav'
    pcm,rate,fs=load_pcm(source)
    out=tmp/'proof'; invoke([source,'--out',out])
    report=json.loads((out/'report.json').read_text())
    rows=list(csv.DictReader((out/'sectors.csv').open()))
    count,error=independent(report,rows,pcm,report['settings']['scale'])
    assert len(rows)==report['paired_cells']
    assert report['layouts']['fixed']['deficit_cells']>0 and report['layouts']['adaptive']['deficit_cells']==0
    for name in ['proof.svg','sectors.csv','report.json','microscope.svg']:
        assert (out/name).read_bytes()==(ROOT/'examples/proof'/name).read_bytes(),name
    assert ET.parse(out/'proof.svg').getroot().tag.endswith('svg')
    assert (ROOT/'examples/proof.png').read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
    check('exported proof / independent signed-sample oracle',input_sha256=report['sha256'],probes=count,max_endpoint_error_um=error)
    brief=tmp/'depth2.wav'; invoke([brief,'--out',out])
    r=json.loads((out/'report.json').read_text())
    assert r['paired_cells']==0 and r['layouts']['fixed']['minimum_land_um'] is None
    assert len((out/'sectors.csv').read_text().splitlines())==1
    check('partial first turn',turns=r['turns'],rows=0)
    stereo=tmp/'stereo.wav'
    with wave.open(str(stereo),'wb') as w:
        w.setparams((2,2,100,0,'NONE','PCM'));w.writeframes(bytes(48))
    for fixture,args in [(stereo,[]),(source,['--outer','1','--band','1']),(source,['--pmax','1']),
                         (source,['--scale','nan']),(tmp/'missing.wav',[])]:
        r=invoke([fixture,'--out',out,*args],False)
        check('rejected input',fixture=fixture.name,flags=args,reason=r.stderr.strip().replace(str(tmp),'TMP'))
    check('help',usage=invoke(['--help']).stdout.splitlines()[0])
if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='pinch-') as td:
        main(Path(td))
    revision=subprocess.run([sys.executable,'-B',str(ROOT/'experiments/revision_checks.py')],capture_output=True,text=True,check=True)
    assert json.loads(revision.stdout)==json.loads((ROOT/'evidence/v3-trials.json').read_text())
    print(json.dumps(results+json.loads(revision.stdout),indent=2))
