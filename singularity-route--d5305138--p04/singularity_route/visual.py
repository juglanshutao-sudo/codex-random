"""Replay original poses in standalone animated SVG; preserve physical aspect ratio."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .model import joints


def comparison(groups,file):
    fig,axes=plt.subplots(1,3,figsize=(11,4.3),layout='constrained')
    styles=[('o','#194f74'),('s','#ce7624'),('x','#21805e')]
    for ax,(group,methods) in zip(axes,groups.items()):
        for (method,r),(marker,color) in zip(methods.items(),styles):
            ax.scatter(1000*r['rms_m'],r['peak_rad_s2'],marker=marker,c=color,label=method,s=70)
        ax.set(title=group.capitalize(),xlabel='RMS tracking error (mm)')
        ax.grid(alpha=.18)
        ax.ticklabel_format(useOffset=False)
    axes[0].set_ylabel('Peak joint acceleration (rad/s²)')
    axes[1].legend(loc='upper center',bbox_to_anchor=(.5,-.22),ncol=3,frameon=False)
    fig.suptitle('Held-out trajectories · equal-weight case means',fontsize=15)
    fig.savefig(file,dpi=140)
    plt.close(fig)


def replay(arm,path,rows,out):
    path=np.asarray(path,dtype=float)
    poses=[joints(arm.lengths,arm.q0)]+[joints(arm.lengths,[r[f'q{i}'] for i in (1,2,3)]) for r in rows]
    actual=np.array([p[-1] for p in poses])
    all_points=np.vstack([path,*poses])
    mid=(all_points.max(axis=0)+all_points.min(axis=0))/2
    scale=610/max(float(np.ptp(all_points,axis=0).max()),1e-12)
    def coords(points):
        screen=(np.asarray(points)-mid)*np.array([scale,-scale])+[400,385]
        return ' '.join(f'{x:.3f},{y:.3f}' for x,y in screen)
    frames=[coords(p) for p in poses]
    duration=arm.dt*len(rows)
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 750">
<title>Planar 3R trajectory replay</title><rect width="800" height="750" fill="#faf8f2"/>
<g font-family="sans-serif" fill="#193749"><text x="38" y="52" font-size="30">Singularity Route</text>
<text x="38" y="85" font-size="17">Three-link arm · {duration:.3g} s loop</text></g>
<g fill="none"><polyline points="{coords(path)}" stroke="#dc8421" stroke-width="7" stroke-dasharray="9 6"/>
<polyline points="{coords(actual)}" stroke="#168477" stroke-width="2"/>
<polyline points="{frames[0]}" stroke="#203e52" stroke-width="9" stroke-linejoin="round">
<animate attributeName="points" values="{';'.join(frames)}" dur="{duration:.12g}s" repeatCount="indefinite"/></polyline></g>
<text x="38" y="710" fill="#193749" font-family="sans-serif" font-size="17">Dashed amber: target     Solid teal: executed endpoint</text></svg>'''
    Path(out,'replay.svg').write_text(svg)
    fig,ax=plt.subplots(figsize=(7,4.8),layout='constrained')
    ax.plot(*path.T,'--',lw=4,color='#dd943d',label='target')
    ax.plot(*actual.T,color='#168477',lw=1.5,label='executed')
    for index,alpha in [(0,.22),(len(poses)//2,1)]:
        ax.plot(*poses[index].T,'o-',alpha=alpha,color='#203e52',lw=3)
    ax.set(aspect='equal',xlabel='x (m)',ylabel='y (m)',title='Three-link arm · initial and midpoint poses')
    ax.legend()
    fig.savefig(Path(out,'frame.png'),dpi=140)
    plt.close(fig)


def movie(arm,path,rows,file):
    """One encoded frame per simulation step, played at simulation speed."""
    from matplotlib.animation import FFMpegWriter, writers
    if not writers.is_available('ffmpeg'):
        raise ValueError('--mp4 needs an ffmpeg executable on PATH')
    path=np.asarray(path)
    actual=np.array([[r['x'],r['y']] for r in rows])
    poses=[joints(arm.lengths,[r[f'q{i}'] for i in (1,2,3)]) for r in rows]
    fig,ax=plt.subplots(figsize=(7,4),layout='constrained')
    ax.plot(*path.T,'--',color='#dd943d',label='target')
    line,=ax.plot([],[],color='#168477',label='executed')
    armline,=ax.plot([],[],'o-',color='#203e52',lw=3)
    ax.update_datalim(np.vstack([*poses,path]))
    ax.autoscale_view()
    ax.set(aspect='equal',xlabel='x (m)',ylabel='y (m)')
    ax.legend()
    writer=FFMpegWriter(fps=1/arm.dt,codec='libx264',extra_args=['-pix_fmt','yuv420p'])
    try:
        with writer.saving(fig,str(file),100):
            for i,pose in enumerate(poses):
                line.set_data(*actual[:i+1].T)
                armline.set_data(*pose.T)
                ax.set_title(f"Trajectory replay · {rows[i]['t']:.3f} s")
                writer.grab_frame()
    finally:
        plt.close(fig)
