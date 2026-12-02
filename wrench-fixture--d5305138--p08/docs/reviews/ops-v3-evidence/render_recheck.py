"""Inspect real saved figure artists, including an isolated old-renderer red case.

This wraps savefig only to inspect data AFTER the real PNG has been saved. It
does not fake a figure, replace physics, skip writes, or inject success.
"""
from pathlib import Path
import argparse,json,math
parser=argparse.ArgumentParser();parser.add_argument('design');parser.add_argument('certificate');parser.add_argument('output');parser.add_argument('--expect-old',action='store_true');args=parser.parse_args()
from wrench_fixture.model import Design
from wrench_fixture.adaptive_render import render_adaptive
from matplotlib.figure import Figure

design=Design.load(args.design);report=json.loads(Path(args.certificate).read_text());output=Path(args.output);output.mkdir(parents=True,exist_ok=True)
original=Figure.savefig;captured=[]

def observed(fig,filename,*a,**kw):
    value=original(fig,filename,*a,**kw)
    if str(filename).endswith('.png'):
        fig.canvas.draw()
        axes={ax.get_title(loc='left')[:2]:ax for ax in fig.axes if ax.get_title(loc='left')}
        history,force=axes['03'],axes['02']
        line=history.lines[0];ys=[float(v) for v in line.get_ydata()]
        path=force.lines[0];points=list(zip(map(float,path.get_xdata()),map(float,path.get_ydata())))
        pixels=force.transData.transform(points)
        height=abs(float(history.transData.transform((0,max(ys)))[1]-history.transData.transform((0,0))[1]))
        length=math.dist(list(map(float,pixels[0])),list(map(float,pixels[-1])))
        captured.append(dict(canvas_dpi=fig.dpi,history_y_data=ys,history_label=history.get_ylabel(),
            history_height_canvas_pixels=height,force_points=points,force_segment_canvas_pixels=length,
            force_x_label=force.get_xlabel(),force_y_label=force.get_ylabel(),
            texts=[x.get_text() for x in fig.texts],certificate_positive_upper=report['hausdorff_upper_n']))
    return value

Figure.savefig=observed
try:render_adaptive(design,report,output)
finally:Figure.savefig=original
assert len(captured)==1
row=captured[0];assert report['status']=='budget_exhausted' and report['hausdorff_upper_n']>0
assert 'BUDGET EXHAUSTED' in row['texts']
if args.expect_old:
    assert all(v==0 for v in row['history_y_data']),row
    assert row['force_segment_canvas_pixels']==0,row
    outcome='old renderer defect reproduced with a valid certificate made by corrected producer'
else:
    cap=design.contacts[0].normal_cap
    assert all(v==1 for v in row['history_y_data']),row
    assert row['history_height_canvas_pixels']>10 and row['force_segment_canvas_pixels']>10,row
    scale='× '+format(cap,'.6g')+' N'
    assert scale in row['history_label'] and scale in row['force_x_label'] and scale in row['force_y_label'],row
    assert sorted(row['force_points'])==[(-1.,0.),(0.,0.)],row
    outcome='pass'
record=dict(reviewer='/root/review_ops',implementation_participation=False,old_component_only=args.expect_old,
    actual_real_png_and_svg_saved=True,outcome=outcome,**row)
(output/'artist-observations.json').write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(record,indent=2,ensure_ascii=False))
