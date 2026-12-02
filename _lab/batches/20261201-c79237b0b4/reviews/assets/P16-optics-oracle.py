import json,math,random,subprocess,tempfile
from pathlib import Path

def search_optimum(fn, qmax):
    # Ternary search in reciprocal focus distance. Endpoint blurs cross once.
    low,high=0,qmax
    for _ in range(150):
        l=low+(high-low)/3
        r=high-(high-low)/3
        if fn(l)>fn(r): low=l
        else: high=r
    return (low+high)/2

def root(fn,lo,hi):
    first=fn(lo)<=0
    assert first != (fn(hi)<=0)
    for _ in range(100):
        mid=(lo+hi)/2
        if (fn(mid)<=0)==first: lo=mid
        else: hi=mid
    return (lo+hi)/2

def main():
    rng=random.Random(2160)
    d=Path(tempfile.mkdtemp(prefix='c792-p16-auto-'));base=json.loads(Path('examples/valley.json').read_text()); cases=[(150.,6000.,12000.),(90.,5000.,math.inf),(50.,2100.,2100.),(90.,180000.,math.inf),(150.,152.,170.)]
    for _ in range(30):
        f=rng.choice([30.,90.,135.,180.,360.]); near=f*rng.uniform(3,120);far=near*rng.uniform(1.5,8) if rng.randrange(3) else math.inf;cases.append((f,near,far))
    windows=empty=0;max_focus=0;max_window=0;max_required=0
    for i,(f,near,far) in enumerate(cases):
        setup=dict(base,focal_length=f'{f:.17g} mm',subject_near=f'{near:.17g} mm',subject_far='inf' if far==math.inf else f'{far:.17g} mm',focus='auto',stops=[2,4,8,16,22,32,64,128])
        path=d/f'{i}.json';path.write_text(json.dumps(setup))
        got=json.loads(subprocess.check_output(['python3','-B','focus.py',str(path),'--pdf',str(d/f'{i}.pdf')],text=True))
        lenseq=lambda q:1/(1/f-q)
        blur_limit=2*450*math.tan(math.radians(1.5/60)/2)*120/406.4
        imag_target=tuple(lenseq(0 if math.isinf(u) else 1/u) for u in (near,far))
        worst=lambda q:max(f*abs(1-lenseq(q)/u) for u in imag_target)
        qmax=0.9999999/f
        q=search_optimum(worst,qmax)
        focus_rel=abs((1/q)/got['focus_mm']-1); max_focus=max(max_focus,focus_rel)
        assert focus_rel<1e-8,(i,focus_rel)
        req=worst(q)/blur_limit
        required_diff=abs(req-got['minimum_f_number_with_optimal_focus']);assert math.isclose(req,got['minimum_f_number_with_optimal_focus'],rel_tol=1e-9,abs_tol=1e-9); max_required=max(max_required,required_diff)
        chosen=next((n for n in setup['stops'] if n>=req),None)
        assert chosen==got['widest_covering_f_number']
        if chosen is None:
            empty+=1;assert got['selected_stop_focus_window_mm'] is None;continue
        windows+=1
        error=lambda x:worst(x)/chosen-blur_limit
        s_low=1/root(error,q,qmax)
        s_high=1/root(error,0,q) if error(0)>0 else math.inf
        for expected,actual in zip([s_low,s_high],got['selected_stop_focus_window_mm']):
            if math.isinf(expected):assert actual=='inf';continue
            rel=abs(expected/actual-1); max_window=max(max_window,rel); assert rel<1e-8,(i,rel)
    print('cases',len(cases),'available windows',windows,'no covering stop',empty,'max relative optimum distance error',max_focus,'max relative focus-window endpoint error',max_window,'max absolute required f-number error',max_required)
if __name__=='__main__':main()
