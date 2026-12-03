"""Render the portable comparison sheet. Text evidence and graphic share one result."""
import csv
import json
import math
import unicodedata

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib import font_manager
from matplotlib.ft2font import FT2Font
from matplotlib.lines import Line2D

COLORS = {"unique":"#276b63", "ambiguous":"#ad6111", "unassigned":"#aa3c53"}
PHASE_COLOR = "#465268"


def save_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_results(out, cfg, obs, result, outside):
    rows, by_state, summary = [], [], []
    for i, (angle, intensity) in enumerate(obs):
        compatible_phases = [name for name, (_, _, edges) in result.items() if edges[i]]
        state = ["unassigned","unique","ambiguous"][min(2, len(compatible_phases))]
        by_state.append(state)
        for name, (lines, assignment, edges) in result.items():
            for j in edges[i] or [None]:
                p = lines[j] if j is not None else None
                selected = j is not None and assignment.get(i) == j
                rows.append(dict(observed_id=i+1,two_theta=angle,intensity=intensity,
                    compatibility=state,phase=name,relation="assigned" if selected else "alternative" if p else "none",
                    hkl=p.label if p else "",predicted=round(p.angle,6) if p else "",
                    observed_minus_predicted=round(angle-p.angle,6) if p else "",
                    predicted_relative=round(p.intensity,4) if p else ""))
    fields = list(rows[0])
    save_csv(out/"peaks.csv",fields,rows)
    inventory = []
    for name,(lines,assignment,_) in result.items():
        reverse = {j:i for i,j in assignment.items()}
        errors = [(obs[i][0]-lines[j].angle)**2 for i,j in assignment.items()]
        summary.append(dict(phase=name,matches=len(reverse),observed=len(obs),unassigned_observations=len(obs)-len(reverse),
                            predicted=len(lines),missing_reflections=len(lines)-len(reverse),
                            rms_deg=round(math.sqrt(sum(errors)/len(errors)),6) if errors else None))
        for j,p in enumerate(lines):
            inventory.append(dict(phase=name,hkl=p.label,multiplicity="+".join(str(n) for _,n in p.families),
                                  two_theta_with_offset=round(p.angle,6),d_angstrom=round(p.d,6),
                                  relative=round(p.intensity,4),observed_id=(reverse[j]+1) if j in reverse else "",
                                  status="assigned" if j in reverse else "missing"))
    save_csv(out/"reflections.csv",["phase","hkl","multiplicity","two_theta_with_offset","d_angstrom","relative","observed_id","status"], inventory)
    save_csv(out/"outside.csv",["two_theta","intensity"],[dict(two_theta=x,intensity=y) for x,y in outside])
    stats = dict(phases=summary,observed=len(obs),outside=len(outside),**{s:by_state.count(s) for s in COLORS})
    (out/"summary.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n")
    draw(out/"overlay.png", cfg, obs, result, by_state, summary)
    return stats


def font_families(text):
    """Select installed text faces with verified glyphs, preserving Latin metrics."""
    default = "DejaVu Sans"
    chosen = [default]
    def coverage(path):
        return set(FT2Font(path).get_charmap())
    required = {ord(ch) for ch in text if not ch.isspace()}
    missing = required - coverage(font_manager.findfont(default))
    if not missing:
        return chosen
    preferred = ["Noto Sans CJK SC", "Microsoft YaHei", "PingFang SC",
                 "Source Han Sans SC", "Noto Sans CJK JP", "WenQuanYi Zen Hei"]
    families = sorted({font.name for font in font_manager.fontManager.ttflist},
                      key=lambda name: (preferred.index(name) if name in preferred else len(preferred), name))
    for family in families:
        if family == default:
            continue
        regular = font_manager.findfont(font_manager.FontProperties(family=[family]))
        bold = font_manager.findfont(font_manager.FontProperties(family=[family], weight="bold"))
        supported = coverage(regular) & coverage(bold)
        if missing & supported:
            chosen.append(family)
            missing -= supported
        if not missing:
            return chosen
    absent = "".join(chr(ch) for ch in sorted(missing)[:12])
    raise ValueError(f"标题或相名缺少可显示 {absent} 的字体。请安装 Noto Sans CJK 或相应文字字体再导出。")


def label_width(text):
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
               for ch in text if not unicodedata.combining(ch))


def fit_edge(chars, limit):
    kept = []
    width = 0
    for ch in chars:
        width += label_width(ch)
        if width > limit:
            break
        kept.append(ch)
    return "".join(kept)


def phase_label(name, number):
    if label_width(name) <= 16:
        return name
    first = fit_edge(name, 12)
    last = fit_edge(reversed(name), 12)[::-1]
    return f"[{number}] {first}\n…{last}"


def draw(path, cfg, obs, result, states, summary):
    """Separate normalized observation and model tracks on a shared 2θ ruler."""
    fonts = font_families(cfg["title"] + "".join(result))
    count = len(result)
    fig, axes = plt.subplots(count+1,1,sharex=True,figsize=(10.5,3.3+1.05*count),
                             gridspec_kw={"height_ratios":[1.65]+[1]*count})
    fig.patch.set_facecolor("#faf9f4")
    fig.subplots_adjust(left=.20 if any(label_width(name) > 16 for name in result) else .15,right=.965,top=1-1.30/(3.3+1.05*count),bottom=1.12/(3.3+1.05*count),hspace=.32)
    fig.text(.04, .95, (cfg["title"][:65]+"…" if len(cfg["title"])>66 else cfg["title"]), fontfamily=fonts, fontsize=18, weight="bold",va="top",color="#202d36")
    fig.text(.04,.95-.42/(3.3+1.05*count),
             f'λ {cfg["wavelength"]:.6f} Å     |     ±{cfg["tolerance"]:g}° matching window     |     model floor {cfg["min_relative"]:g}%     |     offset {cfg["offset"]:+g}°',
             fontsize=9,color="#45545b",va="top")
    for ax in axes:
        ax.set_facecolor("#faf9f4")
        ax.set_ylim(0,105)
        ax.set_yticks([])
        ax.spines[["top","left","right"]].set_visible(False)
        ax.spines["bottom"].set_color("#acb1ad")
        ax.tick_params(axis="x",labelsize=9,color="#acb1ad")
        ax.grid(axis="x",lw=.6,c="#dbdfdc")
        ax.set_axisbelow(True)
    oa=axes[0]
    max_count=max((p[1] for p in obs),default=1) or 1
    for (angle,intensity),state in zip(obs,states):
        oa.vlines(angle,0,100*intensity/max_count,color=COLORS[state],lw=1.7)
        oa.plot(angle,100*intensity/max_count,marker={"unique":"o","ambiguous":"D","unassigned":"x"}[state],
                color=COLORS[state],ms=4)
    def side(ax, title, note):
        ax.text(-.02,.53,title,transform=ax.transAxes,ha="right",va="bottom",fontfamily=fonts,fontsize=10,weight="bold")
        ax.text(-.02,.38,note,transform=ax.transAxes,ha="right",va="top",fontsize=8,color="#46515a")
    side(oa,"Observed",f"{len(obs)} picked")
    legends = [Line2D([],[],color=c,ls="",marker=m,ms=5,label=l)
               for c,m,l in [(COLORS["unique"],"o","one phase"),(COLORS["ambiguous"],"D","shared"),(COLORS["unassigned"],"x","unassigned")]]
    oa.legend(handles=legends,ncol=3,loc="lower right",bbox_to_anchor=(1,1.0),frameon=False,fontsize=8,handlelength=1,columnspacing=1)
    phase_key = []
    for index, (ax,(name,(lines,assigned,_)),s) in enumerate(zip(axes[1:],result.items(),summary), 1):
        chosen = set(assigned.values())
        for j,p in enumerate(lines):
            ax.vlines(p.angle,0,p.intensity,color=PHASE_COLOR,linestyle="solid" if j in chosen else "dashed",lw=1.55)
        label = phase_label(name, index)
        phase_key.append({"track": index, "printed_label": label.replace("\n", " "), "phase": name})
        side(ax, label, f'{s["matches"]}/{len(obs)} matched')
    if any(row["printed_label"] != row["phase"] for row in phase_key):
        save_csv(path.with_name("phase-key.csv"), ["track", "printed_label", "phase"], phase_key)
    axes[-1].set_xlim(cfg["range"])
    axes[-1].set_xlabel("2θ (degrees)  ·  each track normalized to its strongest line",fontsize=9)
    fig.text(.15,.035,"Model sticks: solid = assigned     dashed = missing",color="#46515a",fontsize=8)
    flags = [f"#{i} {angle:.2f}° ({state})" for i,((angle,_),state) in enumerate(zip(obs,states),1)
             if state != "unique"]
    if flags:
        fig.text(.15,.073,"Inspect: " + "   ·   ".join(flags[:3]) + ("   ·   see peaks.csv" if len(flags)>3 else ""),
                 color="#46515a", fontsize=8)
    fig.savefig(path,dpi=150)
    plt.close(fig)
