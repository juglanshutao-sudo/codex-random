"""Render actual trajectory and experimental observations."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation,PillowWriter

INK='#233749'
ORANGE='#b85423'
TEAL='#16847f'
PAPER='#f8f6ed'


def replay(rig,rows,out,still=None):
    if not rows:
        raise ValueError('no accepted states to replay')
    xy=np.array([[float(r[k]) for k in ('bx','by','cx','cy')] for r in rows])
    points=np.vstack([xy[:,:2],xy[:,2:],rig.anchor,rig.pivot])
    lo,hi=points.min(axis=0),points.max(axis=0)
    pad=.16*max(hi-lo)
    fig,ax=plt.subplots(figsize=(6.4,4.8),layout='constrained',facecolor=PAPER)
    ax.set(aspect='equal',xlim=(lo[0]-pad,hi[0]+pad),ylim=(lo[1]-pad,hi[1]+pad),
           xlabel='Horizontal position (m)',ylabel='Height (m)',facecolor=PAPER)
    ax.plot(*np.array([rig.anchor,rig.pivot]).T,':',color=INK,lw=2)
    ax.scatter(*np.array([rig.anchor,rig.pivot]).T,marker='^',s=80,c=INK,zorder=4,label='Fixed pivots')
    trail,=ax.plot([],[],color=TEAL,alpha=.5,lw=1.6)
    rods,=ax.plot([],[],color=INK,lw=3)
    joints=ax.scatter([],[],s=85,zorder=5)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.18),frameon=False)
    title=ax.set_title('',loc='left',color=INK,fontsize=13)
    def draw(i):
        b,c=xy[i,:2],xy[i,2:]
        rods.set_data(*np.array([rig.anchor,b,c,rig.pivot]).T)
        trail.set_data(*xy[:i+1,2:].T)
        joints.set_offsets([b,c])
        joints.set_color([ORANGE,TEAL])
        title.set_text(f"Four-bar motion   /   branch {rig.sign:+d}   /   {float(rows[i]['time']):.3f} s")
    frames=np.unique(np.linspace(0,len(rows)-1,min(90,len(rows)),dtype=int))
    draw(0)
    if still:
        fig.savefig(still,dpi=130)
    anim=FuncAnimation(fig,draw,frames=frames,repeat=True)
    anim.save(out,writer=PillowWriter(fps=15),dpi=95)
    plt.close(fig)


def cost_plot(cells,front,out):
    fig,axes=plt.subplots(1,3,figsize=(10.5,3.9),sharey=True,layout='constrained',facecolor=PAPER)
    for ax,(sign,drive) in zip(axes,[(-1,0.),(1,0.),(1,2.)]):
        ax.set_facecolor(PAPER)
        for method,color,marker in [('rattle',ORANGE,'o'),('rk4',TEAL,'s')]:
            rows=[r for r in cells if (r['sign'],r['drive'],r['method'])==(sign,drive,method) and r['endpoint_m'] is not None]
            ax.scatter([i['cost'] for i in rows],[i['endpoint_m'] for i in rows],
                       label=method.upper(),color=color,marker=marker,s=35)
        edge=sorted((i for i in front if (i['sign'],i['drive'])==(sign,drive)),key=lambda i:i['cost'])
        ax.plot([i['cost'] for i in edge],[i['endpoint_m'] for i in edge],':',color=INK,label='Pareto frontier')
        ax.set(xscale='log',yscale='log',xlabel='Counted solver operations',title=f"Branch {sign:+d} · {'driven' if drive else 'conservative'}")
        ax.set_xticks([150,300,600],labels=["150","300","600"])
        ax.tick_params(axis="x",which="minor",labelbottom=False)
        ax.grid(alpha=.15)
    axes[0].set_ylabel('Endpoint position error (m)')
    axes[-1].legend(fontsize=8)
    fig.suptitle('Four-bar accuracy at measured cost',fontsize=16,color=INK)
    fig.savefig(out,dpi=145)
    plt.close(fig)


def composition_plot(cells,out):
    fig,axes=plt.subplots(1,3,figsize=(10,3.7),sharey=True,layout='constrained',facecolor=PAPER)
    for ax,(sign,drive) in zip(axes,[(-1,0.),(1,0.),(1,2.)]):
        ax.set_facecolor(PAPER)
        for method,color,style in [('rattle',ORANGE,'o-'),('rk4',TEAL,'s--'),('triple',INK,'^:')]:
            group=sorted((i for i in cells if (i['sign'],i['drive'],i['method'])==(sign,drive,method)
                          and i['endpoint_m'] is not None),key=lambda i:i['force'])
            ax.loglog([i['force'] for i in group],[i['endpoint_m'] for i in group],style,color=color,
                      label={'rattle':'RATTLE','rk4':'Projected RK4','triple':'Triple RATTLE'}[method])
        ax.set_xticks([120,240,480,960],labels=['120','240','480','960'])
        ax.tick_params(axis='x',which='minor',labelbottom=False)
        ax.set_title(f"Branch {sign:+d} · {'driven' if drive else 'conservative'}")
        ax.set_xlabel('Forward force calls')
        ax.grid(alpha=.15)
    axes[0].set_ylabel('Endpoint position error (m)')
    axes[-1].legend(fontsize=8)
    fig.suptitle('Signed composition at equal force budgets',color=INK)
    fig.savefig(out,dpi=145)
    plt.close(fig)
