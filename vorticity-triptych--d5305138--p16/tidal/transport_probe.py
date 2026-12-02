"""Independent analytic translation and optional real-grid timing diagnostic."""
from pathlib import Path
from dataclasses import replace
import json,time
import numpy as np
from .core import Fluid,Config
from .score import make_score
from .comparison import mass


def packet(x,y,t):
    rx=(x-.25-.25*t)/.11;ry=(y-.5)/.13
    return np.where((abs(rx)<1)&(abs(ry)<1),np.cos(np.pi*np.clip(rx,-1,1)/2)**4*np.cos(np.pi*np.clip(ry,-1,1)/2)**4,0.)


def run_probe(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    results=[];panels=[]
    for ny in (48,96):
        cfg=Config(nx=2*ny,ny=ny,dye_scale=1,dye_dtype='float64',scalar_velocity='rt0')
        for method in ('bounded-maccormack','fct-mc-ssp2'):
            sim=Fluid(replace(cfg,dye_scheme=method),make_score())
            sim.u[:]=.25;sim.enforce_boundaries()
            sim.dye[0]=packet(sim.dx,sim.dy,0)
            initial=sim.dye[0].copy();m0=mass(sim.dye,sim.h**2)[0]
            n=int(np.ceil(.8/(.4*sim.h/.25)));dt=.8/n
            timer=time.perf_counter()
            for _ in range(n):sim.advect_dye(dt)
            elapsed=time.perf_counter()-timer
            exact=packet(sim.dx,sim.dy,.8);actual=sim.dye[0]
            total=float(actual.sum());cx=float((actual*sim.dx).sum()/total)
            var=float((actual*(sim.dx-cx)**2).sum()/total)
            exact_total=exact.sum();exact_cx=float((exact*sim.dx).sum()/exact_total)
            exact_var=float((exact*(sim.dx-exact_cx)**2).sum()/exact_total)
            report={'ny':ny,'nx':2*ny,'method':method,'steps':n,'dt':dt,'model_seconds':.8,
                    'initial_mass':m0,'final_mass':mass(sim.dye,sim.h**2)[0],
                    'relative_mass_defect':(mass(sim.dye,sim.h**2)[0]-m0)/m0,
                    'relative_l1_error':float(abs(actual-exact).sum()/exact_total),
                    'peak':float(actual.max()),'analytic_sample_peak':float(exact.max()),
                    'minimum':float(actual.min()),'variance_x':var,'analytic_variance_x':exact_var,
                    'variance_broadening':var-exact_var,'transport_seconds':elapsed,
                    'scope':'Manufactured compact translation remains away from zero-flux walls and the gate; prescribed velocity used only in this diagnostic, not the artwork.'}
            if method=='fct-mc-ssp2':
                assert abs(report['relative_mass_defect'])<1e-10 and report['minimum']>=-1e-12
            results.append(report);panels.append((ny,method,sim.dx[0],actual[ny//2],exact[ny//2]))
    fct=[r for r in results if r['method']=='fct-mc-ssp2']
    assert fct[1]['relative_l1_error']<fct[0]['relative_l1_error'],'Refinement must reduce analytic translation error.'
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(12,4),sharey=True,layout='constrained')
    for ax,ny in zip(axes,(48,96)):
        chosen=[r for r in panels if r[0]==ny]
        ax.plot(chosen[0][2],chosen[0][4],color='#485855',ls='--',lw=1.5,label='Analytic translation')
        for _,method,x,q,_ in chosen:ax.plot(x,q,lw=1.5,label=method)
        ax.set(xlim=(.27,.63),ylim=(-.025,1.05),title=f'{2*ny} x {ny} grid',xlabel='x / model length')
        ax.grid(alpha=.16)
    axes[0].set_ylabel('Cell concentration at centre row');axes[1].legend(fontsize=8)
    fig.savefig(output/'analytic-translation.png',dpi=160);plt.close(fig)
    (output/'result.json').write_text(json.dumps({'protocol':'docs/transport-v3-protocol.md','manufactured_case':results},indent=2)+'\n')
    return results
