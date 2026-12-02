"""Printable V3 engineering plates showing certified enclosures and real budgets."""
from fractions import Fraction
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import numpy as np
from . import __version__
from .certified import _sqrt_upper
from .render import BG,INK,MUTED,TEAL,RED,OCHRE,GRID,style,label,arrow


def _poly(ax,points,color,fill=False,dashed=False):
    if not points:return
    p=np.asarray(points)
    if len(p)>2:
        ax.add_patch(Polygon(p,closed=True,facecolor=color if fill else 'none',alpha=.16 if fill else 1,
            edgecolor='none' if fill else color,linewidth=1.8,linestyle='--' if dashed else '-'))
    elif len(p)==2:ax.plot(p[:,0],p[:,1],color=color,linewidth=2.4,linestyle='--' if dashed else '-')
    else:ax.scatter(*p[0],s=60,color=color,zorder=8)


def _plot_scale(values):
    """Keep extreme finite data visible; axis labels disclose the scale in N."""
    largest=max((abs(x) for x in values),default=0.0)
    return largest if largest and (largest<1e-6 or largest>1e6) else 1.0


def render_adaptive(design,report,out):
    style();plt.rcParams['svg.hashsalt']='wrench-fixture-adaptive-'+__version__
    fig=plt.figure(figsize=(15,9.4))
    status=report['status'];good=status in {'target_met','empty'}
    fig.text(.045,.946,'WRENCH / FIXTURE     ·     ADAPTIVE ENCLOSURE',fontsize=12,weight='bold',color=TEAL)
    title=label(design.name,54)
    fig.text(.045,.899,title,fontsize=min(27,27*40/max(40,len(title))),weight='bold')
    fig.text(.045,.858,f"FIXED Tz  {report['external_moment_nm']:g} N m     /     finite contact capacities     /     exact replay passed",fontsize=11,color=MUTED)
    fig.text(.955,.945,'P08  ·  ENGINEERING FOLIO',ha='right',fontsize=10,color=MUTED)
    fig.text(.955,.901,status.upper().replace('_',' '),ha='right',fontsize=15,weight='bold',color=TEAL if good else RED)
    fig.text(.955,.864,f"{report['query_count']} / {report['budget']} support queries",ha='right',fontsize=11,color=MUTED)

    geom=fig.add_axes([.065,.37,.37,.41]);geom.set_title('01   Saved contact geometry',loc='left',pad=19,fontsize=14)
    positions=np.asarray([c.position for c in design.contacts])*1000;origin=np.asarray(design.reference_origin)*1000
    outline=np.asarray(design.outline)*1000 if design.outline else positions
    allp=np.vstack([positions,origin,outline]);span=max(20.,float(np.ptp(allp,axis=0).max()))
    if design.outline:geom.add_patch(Polygon(outline,facecolor='#e4e8e2',edgecolor=INK,linewidth=1.4))
    for index,(c,p) in enumerate(zip(design.contacts,positions)):
        n=np.asarray(c.normal);t=np.array([-n[1],n[0]]);size=.17*span/max(1,c.mu)
        edges=[p+size*(n-c.mu*t),p+size*(n+c.mu*t)];color=OCHRE if c.available else MUTED
        geom.add_patch(Polygon([p,*edges],facecolor=color,edgecolor=color,alpha=.22))
        arrow(geom,p,p+.13*span*n,MUTED,width=1,size=10)
        geom.scatter(*p,s=44,color=TEAL if c.available else MUTED,edgecolor=BG,zorder=9)
        location=p-.18*span*n
        name=str(index+1) if len(design.contacts)>10 else label(c.id,18)
        geom.text(location[0],location[1]+.025*span,name,ha='center',fontsize=9,weight='bold')
        if len(design.contacts)<=10:geom.text(location[0],location[1]-.055*span,f"mu {c.mu:g} / cap {c.normal_cap:g} N",ha='center',fontsize=8,color=MUTED)
    geom.scatter(*origin,marker='+',s=95,color=INK,zorder=10)
    geom.text(origin[0]+.02*span,origin[1]-.06*span,'O',fontsize=9)
    geom.set_xlim(allp[:,0].min()-.45*span,allp[:,0].max()+.45*span)
    geom.set_ylim(allp[:,1].min()-.35*span,allp[:,1].max()+.35*span)
    geom.set_aspect('equal',adjustable='box');geom.set_xlabel('x position [mm]');geom.set_ylabel('y position [mm]');geom.grid(color=GRID,alpha=.65)

    ax=fig.add_axes([.55,.37,.39,.41]);ax.set_title('02   Force slice / inner and outer bounds',loc='left',pad=19,fontsize=14)
    force_scale=_plot_scale(x for p in report['outer_vertices_n'] for x in p)
    force_unit='N' if force_scale==1 else f'× {force_scale:.6g} N'
    inner=[[x/force_scale for x in p] for p in report['inner_vertices_n']]
    outer=[[x/force_scale for x in p] for p in report['outer_vertices_n']]
    _poly(ax,outer,OCHRE,fill=True);_poly(ax,outer,OCHRE,dashed=True)
    _poly(ax,inner,TEAL,fill=True);_poly(ax,inner,TEAL)
    if report['samples']:
        p=np.asarray([s['point_n'] for s in report['samples']])/force_scale;ax.scatter(p[:,0],p[:,1],s=13,color=TEAL,zorder=6)
    if outer:
        p=np.asarray(outer);spread=np.ptp(p,axis=0);pad=max(1.,float(spread.max())*.12)
        ax.set_xlim(p[:,0].min()-pad,p[:,0].max()+pad);ax.set_ylim(p[:,1].min()-pad,p[:,1].max()+pad)
    else:ax.text(.5,.5,'EMPTY MOMENT SLICE',transform=ax.transAxes,ha='center',fontsize=16,color=RED,weight='bold')
    ax.set_aspect('equal',adjustable='box');ax.set_xlabel(f'external Fx [{force_unit}]');ax.set_ylabel(f'external Fy [{force_unit}]');ax.grid(color=GRID,alpha=.65)
    fig.text(.55,.306,'Teal: feasible inner set     Gold dashed: rigorous outer set',fontsize=10,color=MUTED)
    fig.text(.55,.283,'Both refer to the saved rational generator model at this fixed Tz.',fontsize=9,color=MUTED)

    history=fig.add_axes([.075,.09,.36,.135])
    history_unit='N'
    if report['trace']:
        values=[_sqrt_upper(Fraction(row['hausdorff_squared_upper_exact'])) for row in report['trace']]
        history_scale=_plot_scale(values+[report['tolerance_n']])
        history_unit='N' if history_scale==1 else f'× {history_scale:.6g} N'
        target=report['tolerance_n']/history_scale
        history.plot([row['queries'] for row in report['trace']],[v/history_scale for v in values],'o-',color=TEAL,markersize=4,linewidth=1.7)
        history.axhline(target,color=OCHRE,linestyle='--',linewidth=1)
        history.set_yscale('symlog',linthresh=max(1e-9,target*.2))
        history.set_ylim(bottom=0)
    else:history.text(.5,.5,'Exact interval exclusion; no LP queries',transform=history.transAxes,ha='center',fontsize=9)
    history.set_title('03   Proven distance bound during refinement',loc='left',fontsize=12,pad=13)
    history.set_xlabel('support LP queries',fontsize=9);history.set_ylabel(f'upper distance [{history_unit}]',fontsize=9);history.grid(color=GRID,alpha=.6)

    metrics=fig.add_axes([.55,.08,.39,.15]);metrics.axis('off')
    gap=report['hausdorff_upper_n'];area_i=float(Fraction(report['area_inner_exact']));area_o=float(Fraction(report['area_outer_exact']))
    entries=[('Absolute distance target',f"{report['tolerance_n']:g} N"),
             ('Proven distance upper','not applicable' if gap is None else f'{gap:.6g} N'),
             ('Area interval',f'[{area_i:.6g}, {area_o:.6g}] N²'),
             ('Exact dual candidates checked',str(report['exact_candidates_checked']))]
    for index,(name,value) in enumerate(entries):
        y=.91-index*.25;metrics.text(0,y,name,color=MUTED,fontsize=10);metrics.text(1,y,value,ha='right',fontsize=11,weight='bold')
    fig.text(.045,.028,'x right · y up · +Tz counter-clockwise · normals into object · static fixed contacts · SVG suitable for print',fontsize=9,color=MUTED)
    fig.text(.955,.028,'MODEL BOUND / NOT HARDWARE CERTIFICATION',ha='right',fontsize=8.7,color=RED)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    fig.savefig(out/'adaptive.svg',metadata={'Date':None,'Creator':'Wrench Fixture '+__version__},facecolor=BG)
    fig.savefig(out/'adaptive.png',dpi=160,metadata={'Software':'Wrench Fixture '+__version__},facecolor=BG)
    plt.close(fig)
