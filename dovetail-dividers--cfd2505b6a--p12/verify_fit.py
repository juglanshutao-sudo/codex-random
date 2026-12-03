"""Independent end-to-end tolerance checks against vector edges in the actual PDF."""
import itertools
import json
from pathlib import Path
import sys
import tempfile

import fitz

sys.dont_write_bytecode = True
from verify import cli, intersect, pdf_shapes

def close(value, expected, eps=1e-8):
    assert abs(value-expected)<eps, (value,expected)


def check_actual_page_edges(doc, report, profile):
    # Known test fixture: reconstructed from the exported page paths only.
    width, tail_stock, pin_stock=107.1, 12., 18.
    origin=(297-width)/2
    tail_top=106-(2*pin_stock+tail_stock)/2
    pin_top=106-(2*tail_stock+pin_stock)/2
    polys=[pdf_shapes(doc[i])[0] for i in (0,1)]
    max_error=0.
    combinations=0
    for step in range(1,50):
        u=step/50
        face_ys=(tail_top+(1-u)*pin_stock,pin_top+tail_stock+u*pin_stock)
        edges=[]
        for page_idx,(paths,y) in enumerate(zip(polys,face_ys)):
            coords=[]
            for path in paths:
                interval=intersect(path,y)
                if interval:
                    for x in interval:
                        distance=x-origin
                        if .01 < distance < width-.01:
                            coords.append(width-distance if page_idx else distance)
            edges.append(sorted(coords))
        assert len(edges[0])==len(edges[1])==8
        for idx,contact in enumerate(report['flanks']):
            trims=[]
            for board in ['tail','pin']:
                values=profile['flanks'].get(contact['name'],{}).get(board,profile[board])
                if isinstance(values,list):
                    trims.append(values)
                else:
                    trims.append([(1-u)*a+u*b for a,b in zip(values['tip'],values['root'])])
            sign=1 if idx%2==0 else -1
            gaps=[]
            for tail,pin in itertools.product(*trims):
                xt=edges[0][idx]+sign*tail
                xp=edges[1][idx]-sign*pin
                gaps.append(sign*(xt-xp))
                combinations+=1
            theor=[(1-u)*a+u*b for a,b in zip(contact['tip']['gap'],contact['root']['gap'])]
            max_error=max(max_error,abs(min(gaps)-theor[0]),abs(max(gaps)-theor[1]))
    assert max_error < .001
    return combinations,max_error


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        profile=json.loads(Path('examples/fit-profile.json').read_text())
        stock='examples/near-limit.json'
        args=(stock,'--tails','4','--fit')
        resultdir=tmp/'out'
        cli(*args,'examples/fit-profile.json','--out',resultdir)
        data=json.loads((resultdir/'fit-report.json').read_text())
        events=data['thresholds_from_tip']
        assert [(e['flank'],e['kind']) for e in events]==[('T2.R','interference'),('T3.L','loose')]
        close(events[0]['threshold_depth'],3.6)
        close(events[1]['threshold_depth'],18*4/17)
        cut=next(f for f in data['flanks'] if f['name']=='T2.R')
        # Left-to-right sample arithmetic: flank T2.R at the tip is x=49.50 mm.
        close(cut['tip']['nominal_from_a'],49.5)
        for value,expect in zip(cut['tip']['tail_from_a'] + cut['tip']['pin_from_b'],[49.52,49.54,57.50,57.52]):
            close(value,expect)
        rejected=[s for s in data['slots'] if s['worst_tool_margin']<0]
        assert len(rejected)==1 and rejected[0]['board']=='tail'
        close(rejected[0]['worst_tool_margin'],-.04)
        with fitz.open(resultdir/'pair.pdf') as doc:
            count,worst=check_actual_page_edges(doc,data,profile)
        for file in resultdir.iterdir():
            assert file.read_bytes()==(Path('demo/near-limit')/file.name).read_bytes(),file.name
        spec=tmp/'edge.json'
        boundary=dict(tail=[0,0],pin=[0,.12],gap_limit=.12,chisel_extra=.1)
        spec.write_text(json.dumps(boundary))
        exact=tmp/'exact'
        cli(*args,spec,'--out',exact)
        exact_data=json.loads((exact/'fit-report.json').read_text())
        assert not exact_data['thresholds_from_tip']
        close(min(s['worst_tool_margin'] for s in exact_data['slots']),0)
        spec.write_text(json.dumps(dict(boundary,pin=[-.1,.2])))
        tied=tmp/'ties'
        cli(*args,spec,'--out',tied)
        ties=json.loads((tied/'fit-report.json').read_text())['thresholds_from_tip']
        assert len(ties)==16 and all(e['threshold_depth']==0 for e in ties)
        for bad in [dict(profile,flanks={'T5.L':{}}), dict(profile,tail=[.1,-.1]),
                    dict(profile,pin=[-9,9]),dict(profile,gap_limit=float('nan'))]:
            spec.write_text(json.dumps(bad))
            cli(*args,spec,'--out',tmp/'rejected',code=2)
            assert not (tmp/'rejected').exists()
        print(json.dumps(dict(pair=data['pair'],actual_PDF_corners=count,
             max_envelope_error_mm=round(worst,9),first_thresholds_mm=events,
             narrowest_socket=rejected[0],inclusive_limit_ok=True,tied_tip_events=len(ties),
             invalid_profile_rejections=4),ensure_ascii=False,indent=2))
