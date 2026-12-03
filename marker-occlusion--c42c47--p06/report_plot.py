"""A paginated trajectory and decision sheet for review and selected exports."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

INK = '#233c38'
PAPER = '#faf9f5'
COLORS = {'Refused':'#a33f28', 'Candidate':'#495f85', 'Applied':'#007765'}
REASONS = {'few_donors':'Fewer than 3 donors', 'collinear':'Collinear donors',
           'left_support':'Too few left checks', 'right_support':'Too few right checks',
           'left_error':'Left P95 above limit','right_error':'Right P95 above limit',
           'donor_drift':'Donor edge drift'}


def decision_text(row):
    if row['selected']:
        return 'Applied'
    return 'Refused' if row['reasons'] else 'Candidate'


def side_text(side):
    return f"{side['n']} / {side['p95_mm']:.2f}" if side['n'] else '0 / —'


def plot(folder, trial, target, gaps, report, tol, cal):
    written = sum(row['last']-row['first']+1 for row in report if row['selected'])
    pages = max(1,(len(gaps)+5)//6)
    x = np.arange(len(trial.xyz))+trial.first
    for page in range(pages):
        subset = list(zip(gaps[6*page:6*page+6],report[6*page:6*page+6]))
        height = 6.50 + .45*max(1,len(subset))
        f,axes = plt.subplots(4,1,figsize=(11,height),sharex=True)
        f.patch.set_facecolor(PAPER)
        bottom = (1.05+.45*max(1,len(subset)))/height
        f.subplots_adjust(top=1-1.15/height,bottom=bottom+.22/height,hspace=.28,left=.105,right=.965)
        f.text(.065,1-.38/height,f'{trial.labels[target]}   /   Gap review',size=22,weight='bold',color=INK)
        f.text(.965,1-.35/height,f'{written} frames written to TRC',ha='right',size=15,
               color=COLORS['Applied'] if written else INK)
        f.text(.065,1-.70/height,f'{trial.hz:g} Hz     |     Calibration {cal[0]}–{cal[1]}     |     Each side ≥ 5 checks, P95 ≤ {tol:g} mm',size=11,color=INK)
        f.text(.965,1-.70/height,f'Sheet {page+1} of {pages}',ha='right',size=10,color=INK)
        for j,ax in enumerate(axes):
            ax.set_facecolor(PAPER)
            if j < 3:
                ax.plot(x,trial.xyz[:,target,j],color=INK,lw=1.3)
            else:
                ax.axhline(tol,color='#84746a',lw=1,ls=':')
                drift_values = [d for g,_ in subset for _,_,_,d in g['frames'] if d is not None]
                ax.set_ylim(0,max([tol,*drift_values])*1.12)
            ax.axvspan(*cal,color='#c7c8b8',alpha=.26)
            ax.set_ylabel(f'{"XYZ"[j]} (mm)' if j<3 else 'Drift (mm)',fontsize=10)
            ax.grid(axis='y',color='#deded4',lw=.6)
            ax.spines[['top','right']].set_visible(False)
            ax.tick_params(labelsize=9)
            for g,row in subset:
                ink=COLORS[decision_text(row)]
                lo,hi=row['first'],row['last']
                ax.axvspan(lo-.5,hi+.5,color=ink,alpha=.13)
                if j<3:
                    ys=[p[j] if p is not None else np.nan for _,p,_,_ in g['frames']]
                else:
                    ys=[drift if drift is not None else np.nan for _,_,_,drift in g['frames']]
                ax.plot(np.arange(lo,hi+1),ys,color=ink,lw=2.6,ls='-' if row['selected'] or j==3 else '--')
        if pages>1 and subset:
            axes[-1].set_xlim(max(x[0],subset[0][1]['first']-15),min(x[-1],subset[-1][1]['last']+15))
        axes[-1].set_xlabel('C3D frame',fontsize=10)
        lefts = [.065,.202,.34,.475,.615]
        y = bottom-.46/height
        for x0,h in zip(lefts,['FRAMES','TRC DECISION','LEFT n / P95','RIGHT n / P95','PRIMARY REASON']):
            f.text(x0,y,h,fontsize=9,color='#51615e',weight='bold')
        for k,(_,row) in enumerate(subset):
            y -= .45/height
            state = decision_text(row)
            reasons = [REASONS[r] for r in row['reasons']]
            reason = reasons[0] if reasons else ('Explicit selection' if row['selected'] else 'Eligible for selection')
            if len(reasons)>1:
                reason += f'  (+{len(reasons)-1})'
            fields=[f"{row['first']}–{row['last']}",state,side_text(row['holdout']['left']),
                    side_text(row['holdout']['right']),reason]
            for j,(x0,value) in enumerate(zip(lefts,fields)):
                f.text(x0,y,value,fontsize=11,color=COLORS[state] if j==1 else INK,
                       weight='bold' if j==1 else 'normal')
        if not subset:
            f.text(.065,y-.4/height,'No missing target frames.',color=INK)
        f.text(.065,.14/height,'P95 in mm. Dashed segments are estimates available for review. Each applied frame is in selected.trc.',size=9,color='#51615e')
        filename = 'review.png' if page==0 else f'review-{page+1}.png'
        f.savefig(folder/filename,dpi=125)
        plt.close(f)
