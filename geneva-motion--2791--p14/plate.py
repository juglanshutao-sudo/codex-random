"""Render a static teaching plate with the geometry and derivatives of one turn."""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle


def draw(m, path):
    ink, teal, orange = '#182c42', '#007c78', '#c25123'
    fig = plt.figure(figsize=(12, 7), facecolor='#f9f8f4', layout='constrained')
    fig.suptitle(f"External Geneva wheel  /  {m.slots} slots", x=.02, ha='left',
                 size=20, weight='bold', color=ink)
    gs = fig.add_gridspec(4, 2, width_ratios=[1.05, 1.32], height_ratios=[1, 1, 1, .35])
    geo = fig.add_subplot(gs[:3, 0], aspect='equal')
    c, r = m.center, m.radius
    geo.add_patch(Circle((0, 0), r, fill=False, color='#9ca9ae', ls='--', lw=1))
    min_r, max_r = c-r, c*math.cos(m.half_step)
    geo.add_patch(Circle((c, 0), max_r, fill=False, color='#c5cecf', ls=':', lw=1))
    # Three rays show the same slot at entry, mid-index and exit.
    for f, color, style in [(0, '#84979a', '--'), (.5, teal, '-'), (1, '#84979a', '--')]:
        p = m.at(f*m.moving_fraction*m.period)
        theta = math.pi+m.half_step+p['wheel_rad']
        vx, vy = math.cos(theta), math.sin(theta)
        geo.plot([c, c+min_r*vx], [0, min_r*vy], color=color, ls=':', lw=1)
        geo.plot([c+min_r*vx, c+max_r*vx], [min_r*vy, max_r*vy],
                 color=color, ls=style, lw=2.2)
        geo.plot(p['pin_x_mm'], p['pin_y_mm'], 'o', color=color, ms=5)
    phases = [-m.beta+2*m.beta*j/160 for j in range(161)]
    geo.plot([r*math.cos(u) for u in phases], [r*math.sin(u) for u in phases],
             color=orange, lw=3, label='Pin path during index')
    geo.plot([0,r], [0,0], color=orange, lw=1.3)
    geo.plot([0,c], [0,0], 'o', color=ink, ms=4)
    for x, label, offset in [(0, 'A · crank', (-8, 10)), (c, 'B · wheel', (3, 10))]:
        geo.annotate(label, (x,0), xytext=offset, textcoords='offset points', color=ink)
    geo.set_title('Pin and slot centreline', loc='left', color=ink, weight='bold')
    geo.set_xlabel('x  [mm]'); geo.set_ylabel('y  [mm]')
    geo.legend(loc='lower left', fontsize=8, frameon=False)
    geo.margins(.09)
    # Separate segments at each transition to avoid drawing fictitious alpha values.
    cut = 360*m.moving_fraction
    fields = [('wheel_rad', 'Wheel angle  [°]', 180/math.pi),
              ('omega_rad_s', 'Velocity  [rad/s]', 1),
              ('alpha_rad_s2', 'Acceleration  [rad/s²]', 1)]
    rows = [m.at(m.moving_fraction*m.period*j/320) for j in range(321)]
    for i, (key, title, scale) in enumerate(fields):
        ax = fig.add_subplot(gs[i, 1])
        ax.axvspan(0, cut, color='#dcefea')
        for x in [0, cut]:
            ax.axvline(x, lw=.8, color='#739d98', ls=':')
        values = [row[key] for row in rows]
        if key == 'alpha_rad_s2':
            values[0], values[-1] = rows[0]['alpha_right_rad_s2'], rows[-1]['alpha_left_rad_s2']
        ax.plot([p['phase_deg'] for p in rows], [v*scale for v in values], color=teal, lw=2)
        stop = (-m.step if key == 'wheel_rad' else 0)*scale
        ax.plot([cut, 360], [stop, stop], color=ink, lw=1.6)
        if key == 'alpha_rad_s2':
            ax.scatter([0,cut,cut,360], [values[0],values[-1],0,0], facecolor='white',
                       edgecolor=teal, zorder=4, s=20)
        ax.set(xlim=(-5,365), xticks=[0,90,180,270,360])
        ax.set_title(title, loc='left', fontsize=11, color=ink)
        if i<2:
            ax.tick_params(labelbottom=False)
        else:
            ax.set_xlabel('Driver phase since entry  [°]')
    footer = fig.add_subplot(gs[3,:]); footer.axis('off')
    footer.text(.01,.65, f"INDEX  {cut:.2f}°   /   {m.moving_fraction*m.period:.4g} s      "
                f"DWELL  {360-cut:.2f}°   /   {(1-m.moving_fraction)*m.period:.4g} s      "
                f"INPUT  {m.rpm:g} rpm      CENTRES  {c:g} mm", fontsize=10, color=ink)
    footer.text(.01,.12, "Curves cover one input turn. Open markers show one-sided acceleration limits. "
                "Ideal rigid-body model.", fontsize=9, color='#4f606c')
    for ax in fig.axes[:-1]:
        ax.set_facecolor('white'); ax.spines[['top','right']].set_visible(False)
        ax.tick_params(labelsize=8); ax.grid(axis='y', lw=.45, alpha=.35)
    fig.savefig(path, dpi=135, metadata={'Software':'Geneva motion handbook'})
    plt.close(fig)
