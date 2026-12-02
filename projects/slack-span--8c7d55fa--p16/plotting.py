"""Produce a static, printable profile and tension figure."""
def plot(curve, marks, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    teal, amber, ink = '#08685e', '#ac5718', '#18352f'
    with plt.rc_context({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.edgecolor': '#afbab6', 'text.color': ink,
                         'axes.labelcolor': ink, 'xtick.color': ink, 'ytick.color': ink}):
        fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.7), width_ratios=[1.45, 1],
                                 layout='constrained', facecolor='#fcfbf6')
        try:
            fig.suptitle('Suspended cable     /     geometry and section force',
                         fontsize=17, fontweight='bold', x=.025, ha='left')
            profile, forces = axes
            sample = list(curve.marks(320))
            for ax in axes:
                ax.set_facecolor('#fcfbf6')
                ax.grid(True, color='#dce2dd', linewidth=.65)
                ax.spines[['right', 'top']].set_visible(False)
                ax.ticklabel_format(useOffset=False)
            start, end = marks[0], marks[-1]
            profile.plot([start.x_m,end.x_m], [start.y_m,end.y_m], '--',
                         color='#777b77', label='Support chord', lw=1)
            profile.plot([m.x_m for m in sample], [m.y_m for m in sample],
                         color=teal, label='Cable', lw=2.5)
            profile.scatter([m.x_m for m in marks], [m.y_m for m in marks],
                            s=16, edgecolors=teal, facecolors='#fcfbf6', zorder=3,
                            label='Arc-length stations')
            profile.scatter([start.x_m, end.x_m], [start.y_m, end.y_m], s=40,
                            marker='s', color=ink, zorder=4, label='Supports')
            profile.set_aspect('equal', adjustable='box')
            profile.set(xlabel='Horizontal position x (m)', ylabel='Elevation y (m)')
            profile.set_title('Cable profile', loc='left', fontweight='bold')
            profile.legend(loc='best', fontsize=8, framealpha=.94)
            distances = [m.s_m for m in sample]
            forces.plot(distances, [m.tension_N for m in sample], lw=2.4,
                        color=teal, label='Tension magnitude')
            forces.plot(distances, [m.tangent_y_N for m in sample], lw=1.8,
                        color=amber, label='Vertical component (+ up)')
            forces.axhline(float(curve.a*curve.weight), color=ink, ls='--',
                           lw=1.3, label='Horizontal component')
            forces.axhline(0, color='#999', lw=.8)
            forces.set(xlabel='Arc length from left s (m)', ylabel='Force (N)')
            forces.set_title('Rightward tangent force', loc='left', fontweight='bold')
            forces.legend(loc='best', fontsize=8, framealpha=.94)
            fig.savefig(path, dpi=144)
        finally:
            plt.close(fig)
