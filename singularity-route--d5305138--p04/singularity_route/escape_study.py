"""Targeted V3 cases, paired with the saved calibration winners."""
from dataclasses import asdict
from pathlib import Path
import json
import numpy as np
from .control import Arm, METHODS, track, metrics
from .escape import Policy
from .study import case,write_csv
from .visual import replay


def dump(file,data):
    file.write_text(json.dumps(data,indent=2)+'\n')


def cases():
    for label,radius,angle in [('known',.95,0),('rotated',.97,.7),
                               ('outward',1.05,0),('tight',.95,0)]:
        narrow=label=='tight'
        arm=Arm([.5,.3,.2],[angle,0,0],[0 if narrow else -np.pi]*3,
                [1e-6 if narrow else np.pi]*3,[2]*3,.05)
        axis=np.array([np.cos(angle),np.sin(angle)])
        yield label,arm,np.vstack([axis,np.tile(radius*axis,(20,1))])
    arm,path,_=case('far',0,.025,0,True)
    yield 'ordinary',arm,path


def summarize(rows):
    counts={k:sum(r[k] for r in rows) for k in ('stationary','attempts','skips','probe_fk',
                                                 'comparison_fk','extra_svd','rejected','accepted')}
    return dict(**metrics(rows),final_m=rows[-1]['error_m'],
                peak_velocity=max(abs(r[f'vel{j}']) for r in rows for j in (1,2,3)),
                executed_rad=sum(np.linalg.norm([r[f'vel{j}'] for j in (1,2,3)])*rows[0]['t'] for r in rows),
                base_svd=len(rows),budget_exhausted_steps=sum(r['decision']=='budget_exhausted' for r in rows),
                **counts)


def experiment(out):
    from matplotlib import pyplot as plt
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    summary=[]
    winners={'pinv':(0.,.14),'fixed-dls':(.008,.14),'adaptive-dls':(.025,.05)}
    fig,axes=plt.subplots(1,3,figsize=(10,3.5),layout='constrained',sharey=True)
    for label,arm,path in cases():
        folder=out/label
        folder.mkdir(exist_ok=True)
        dump(folder/'arm.json',{k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in vars(arm).items()})
        write_csv(folder/'path.csv',[dict(x=x,y=y) for x,y in path])
        for i,method in enumerate(METHODS):
            for mode in ('observe','poll'):
                policy=Policy(mode)
                rows=track(arm,path,method,*winners[method],policy=policy)
                write_csv(folder/f'{method}-{mode}.csv',rows)
                summary.append(dict(case=label,method=method,mode=mode,**summarize(rows)))
                if label=='known':
                    ax=axes[i]
                    ax.plot([0]+[r['t'] for r in rows],[50]+[1000*r['error_m'] for r in rows],
                            '--' if mode=='observe' else '-',label=mode)
                    ax.set(title=method,xlabel='Time (s)')
                    if method=='adaptive-dls' and mode=='poll':
                        replay(arm,path,rows,folder)
    axes[0].set_ylabel('Distance to held target (mm)')
    axes[-1].legend()
    fig.suptitle('Reachable radial target from an exactly straight arm')
    fig.savefig(out/'radial.png',dpi=140)
    plt.close(fig)
    write_csv(out/'summary.csv',summary)
    for mode in ('observe','poll'):
        dump(out/f'{mode}.json',asdict(Policy(mode)))
    return summary
