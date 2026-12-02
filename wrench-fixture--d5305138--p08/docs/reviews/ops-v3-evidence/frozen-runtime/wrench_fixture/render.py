"""Original engineering plates from computed results; headless Agg, not screenshots."""
from pathlib import Path
import math
import unicodedata
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Arc, FancyArrowPatch, Polygon, Rectangle
import numpy as np

BG, INK, MUTED = "#f5f2eb", "#142d36", "#657078"
TEAL, RED, OCHRE, GRID = "#117c79", "#c14f36", "#c8943f", "#d7ddd9"


def style():
    installed = {f.name for f in font_manager.fontManager.ttflist}
    fonts = ["DejaVu Sans"] + [n for n in ["Noto Sans CJK SC", "Noto Sans CJK JP", "Microsoft YaHei", "SimHei"] if n in installed]
    plt.rcParams.update({"font.family": fonts, "font.size": 10, "text.color": INK,
                         "axes.labelcolor": INK, "axes.edgecolor": GRID, "xtick.color": MUTED, "ytick.color": MUTED,
                         "figure.facecolor": BG, "axes.facecolor": BG, "axes.titleweight": "bold", "svg.hashsalt": "wrench-fixture-1.0.1"})


def label(text, width=24):
    result, used = "", 0
    for character in text:
        used += 2 if unicodedata.east_asian_width(character) in {"W", "F"} else 1
        if used > width:
            return result + "…"
        result += character
    return result


def save(fig, out, name):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.svg", facecolor=BG, metadata={"Date": None, "Creator": "Wrench Fixture 1.0.1"})
    fig.savefig(out / f"{name}.png", facecolor=BG, dpi=160, metadata={"Software": "Wrench Fixture 1.0.1"})
    plt.close(fig)


def arrow(ax, start, end, color, width=1.8, size=14, **kwargs):
    if np.linalg.norm(np.asarray(end) - start) > 1e-12:
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", color=color, linewidth=width, mutation_scale=size, zorder=7, **kwargs))


def render_workbench(design, report, out):
    style()
    chosen = next(c for c in report["cases"] if c["id"] == report["display_case"])
    case, nominal, domain = design.case(chosen["id"]), chosen["nominal"], report["force_domain"]
    feasible = nominal["status"] == "feasible"
    fig = plt.figure(figsize=(15, 9.4))
    fig.text(.045, .946, "WRENCH / FIXTURE", fontsize=12, weight="bold", color=TEAL)
    name = label(design.name, 58)
    fig.text(.045, .899, name, fontsize=min(27, 27 * 40 / max(40, len(name))), weight="bold")
    fig.text(.045, .863, f"CASE  {label(case.id, 24)}    /    fixed-contact planar statics    /    finite normal-force caps", fontsize=11, color=MUTED)
    fig.text(.955, .945, "P08  ·  ENGINEERING FOLIO", ha="right", fontsize=10, color=MUTED)
    fig.text(.955, .901, "FEASIBLE" if feasible else nominal["status"].upper().replace("_", " "), ha="right",
             fontsize=17 if feasible else 12, weight="bold", color=TEAL if feasible else RED)
    fig.text(.955, .869, "independent equilibrium check passed" if feasible else nominal.get("limitation", "inspect numerical report").replace("_", " "),
             ha="right", fontsize=10, color=MUTED)

    ax = fig.add_axes([.06, .36, .42, .43])
    ax.set_title("01   Contact mechanics", loc="left", pad=20, fontsize=14)
    points = np.asarray([c.position for c in design.contacts]) * 1000
    origin = np.asarray(design.reference_origin) * 1000
    outline = np.asarray(design.outline) * 1000 if design.outline else points
    all_positions = np.vstack([points, origin, outline])
    span = max(40.0, float(np.ptp(all_positions, axis=0).max()))
    if design.outline:
        ax.add_patch(Polygon(outline, facecolor="#e4e8e2", edgecolor=INK, linewidth=1.4, zorder=1))
    else:
        lo, hi = points.min(axis=0), points.max(axis=0)
        for j in range(2):
            if hi[j] - lo[j] < .2 * span:
                lo[j] -= .15 * span
                hi[j] += .15 * span
        ax.add_patch(Rectangle(lo, hi[0] - lo[0], hi[1] - lo[1], facecolor="#e4e8e2", edgecolor=INK, linewidth=1.4, zorder=1))
    allocation = {r["id"]: r for r in nominal.get("contacts", [])}
    force_scale = .31 * span / max(1.0, math.hypot(*case.wrench[:2]), *(math.hypot(*r["force_n"]) for r in allocation.values()))
    dense = len(design.contacts) > 12
    for i, (contact, point) in enumerate(zip(design.contacts, points)):
        normal = np.asarray(contact.normal)
        tangent = np.array([-normal[1], normal[0]])
        color = OCHRE if contact.available else "#aab1b1"
        length = .22 * span / max(1.0, contact.mu)
        edges = [point + length * (normal - contact.mu * tangent), point + length * (normal + contact.mu * tangent)]
        ax.add_patch(Polygon([point, *edges], facecolor=color, edgecolor=color, alpha=.18, zorder=2))
        for edge in edges:
            ax.plot([point[0], edge[0]], [point[1], edge[1]], color=color, linewidth=1, zorder=3)
        arrow(ax, point, point + .16 * span * normal, MUTED, width=1, size=9, linestyle="--")
        ax.scatter(*point, s=45, color=TEAL if contact.available else MUTED, edgecolors=BG, linewidth=1.4, zorder=8)
        row = allocation.get(contact.id)
        if row:
            arrow(ax, point, point + force_scale * np.asarray(row["force_n"]), TEAL, width=2.2)
        location = point - .14 * span * normal
        name = str(i + 1) if dense else label(contact.id, 19) + (" [off]" if not contact.available else "")
        ax.text(location[0], location[1] + .035 * span, name, ha="center", va="bottom", fontsize=9 if dense else 10, weight="bold")
        if not dense:
            detail = f"{row['normal_n']:.1f} / {contact.normal_cap:g} N" if row else f"cap {contact.normal_cap:g} N"
            ax.text(location[0], location[1] - .02 * span, detail, ha="center", va="top", fontsize=9, color=MUTED)
    ax.plot(*origin, marker="+", color=INK, markersize=10, zorder=6)
    ax.annotate("O", origin, xytext=(5, -13), textcoords="offset points", fontsize=10)
    ext = np.asarray(case.wrench[:2])
    arrow(ax, origin, origin + force_scale * ext, RED, width=2.5, size=16)
    ax.text(.98, .04, f"F = ({ext[0]:g}, {ext[1]:g}) N", transform=ax.transAxes, ha="right", color=RED, fontsize=10,
            bbox={"facecolor": BG, "edgecolor": "none", "alpha": .9, "pad": 3})
    if case.wrench[2]:
        radius = .105 * span
        ax.add_patch(Arc(origin, 2 * radius, 2 * radius, theta1=30, theta2=290, color=RED, lw=1.7, zorder=5))
        a, b = (270, 291) if case.wrench[2] > 0 else (51, 30)
        arc_point = lambda degree: origin + radius * np.array([math.cos(math.radians(degree)), math.sin(math.radians(degree))])
        arrow(ax, arc_point(a), arc_point(b), RED, width=1.8, size=11)
        ax.text(origin[0] + 1.3 * radius, origin[1] + 1.2 * radius, f"{case.wrench[2]:g} N m", color=RED, fontsize=9)
    pad = .38 * span
    ax.set_xlim(all_positions[:, 0].min() - pad, all_positions[:, 0].max() + pad)
    ax.set_ylim(all_positions[:, 1].min() - pad, all_positions[:, 1].max() + pad)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x position [mm]")
    ax.set_ylabel("y position [mm]")
    ax.grid(color=GRID, lw=.7, alpha=.7)
    ax.text(0, -.22, "Teal: reaction   Ochre: friction cone   Red: external load" + ("   Numbers: contact order" if dense else ""),
            transform=ax.transAxes, fontsize=9, color=MUTED)

    domain_ax = fig.add_axes([.585, .36, .355, .43])
    domain_ax.set_title(f"02   External force slice  /  Tz = {case.wrench[2]:g} N m", loc="left", pad=20, fontsize=14)
    vertices = np.asarray(domain.get("vertices", []))
    if len(vertices) >= 3:
        domain_ax.add_patch(Polygon(vertices, facecolor=TEAL, edgecolor=TEAL, alpha=.15, linewidth=2))
        closed = np.vstack([vertices, vertices[0]])
        domain_ax.plot(closed[:, 0], closed[:, 1], color=TEAL, linewidth=1.8)
    elif len(vertices):
        domain_ax.plot(vertices[:, 0], vertices[:, 1], color=TEAL, marker="o", linewidth=2)
    else:
        domain_ax.text(.5, .55, "No feasible slice" if domain["status"] == "empty" else "Slice unverified", transform=domain_ax.transAxes, ha="center", color=RED, fontsize=15)
    domain_ax.axhline(0, color=GRID, lw=1)
    domain_ax.axvline(0, color=GRID, lw=1)
    if any(case.tolerance[:2]):
        domain_ax.add_patch(Rectangle((case.wrench[0] - case.tolerance[0], case.wrench[1] - case.tolerance[1]),
                                      2 * case.tolerance[0], 2 * case.tolerance[1], edgecolor=RED, facecolor="none", linestyle="--", linewidth=1.2))
    domain_ax.scatter(*case.wrench[:2], color=RED, marker="o" if feasible else "x", s=65, zorder=8)
    domain_ax.annotate("requested load", case.wrench[:2], xytext=(8, 10), textcoords="offset points", fontsize=10, color=RED)
    limits = np.vstack([vertices, case.wrench[:2], [0, 0]]) if len(vertices) else np.asarray([case.wrench[:2], [0, 0]])
    fpad = max(5.0, float(np.ptp(limits, axis=0).max()) * .16)
    domain_ax.set_xlim(limits[:, 0].min() - fpad, limits[:, 0].max() + fpad)
    domain_ax.set_ylim(limits[:, 1].min() - fpad, limits[:, 1].max() + fpad)
    domain_ax.set_xlabel("external Fx [N]")
    domain_ax.set_ylabel("external Fy [N]")
    domain_ax.grid(color=GRID, lw=.7, alpha=.7)
    domain_ax.text(0, -.22, f"Feasible inner polygon · {domain['samples_requested']} support directions\nDashed box: Fx/Fy radii only; full wrench box checked separately.",
                   transform=domain_ax.transAxes, fontsize=9, color=MUTED, linespacing=1.5)

    bars = fig.add_axes([.12, .075, .35, .13])
    contacts = list(design.contacts)
    if len(contacts) > 8:
        contacts = sorted(contacts, key=lambda c: allocation.get(c.id, {}).get("normal_n", 0), reverse=True)[:8]
    bars.set_title("03   Normal-force allocation" + (" / top 8" if len(design.contacts) > 8 else ""), loc="left", pad=10, fontsize=12)
    ys = np.arange(len(contacts))
    utilization = [allocation.get(c.id, {}).get("normal_n", 0) / c.normal_cap if c.normal_cap else 0 for c in contacts]
    bars.barh(ys, [1] * len(contacts), height=.5, color="#e1e5de")
    bars.barh(ys, utilization, height=.5, color=TEAL if feasible else RED)
    bars.set_yticks(ys, [label(c.id, 20) for c in contacts], fontsize=9)
    bars.invert_yaxis()
    bars.set_xlim(0, 1.32)
    bars.set_xticks([0, .5, 1], ["0", "50%", "100% cap"], fontsize=8)
    for i, c in enumerate(contacts):
        row = allocation.get(c.id)
        bars.text(1.04, i, f"{row['normal_n']:.1f} N" if row else "—", va="center", fontsize=9)
    for spine in ["top", "right", "left"]:
        bars.spines[spine].set_visible(False)
    if not feasible:
        bars.text(.5, .45, "No verified allocation", transform=bars.transAxes, ha="center", color=RED, fontsize=11)

    metrics = fig.add_axes([.585, .068, .355, .145])
    metrics.axis("off")
    capacity, uncertainty = chosen["load_factor"], chosen["tolerance"]
    uncertain_label = {"nominal_not_verified_feasible": "nominal unavailable", "numerical_uncertainty": "unverified", "unbounded": "unbounded"}.get(uncertainty["status"], uncertainty["status"])
    values = [("Minimum total normal", f"{nominal['total_normal_n']:.2f} N" if feasible else "not feasible"),
              ("Wrench load multiplier", f"{capacity['factor']:.3f}" if capacity.get("factor") is not None else capacity["status"]),
              ("Tolerance-box multiplier", f"{uncertainty['scale_margin']:.3f}" if uncertainty.get("scale_margin") is not None else uncertain_label),
              ("Unlimited-force closure", "yes" if report["force_closure"]["force_closure"] else "no")]
    for i, (heading, value) in enumerate(values):
        metrics.text(0, .94 - i * .22, heading, fontsize=10, color=MUTED)
        metrics.text(1, .94 - i * .22, label(value, 25), ha="right", fontsize=11, weight="bold", color=TEAL if feasible else INK)
    fig.text(.045, .027, "x right · y up · +Tz counter-clockwise · normals into object · arrows scaled for clarity · fixed contacts / rigid body / static model", fontsize=8.6, color=MUTED)
    fig.text(.955, .027, "NOT A HARDWARE CERTIFICATION", ha="right", fontsize=8.6, color=RED)
    save(fig, out, "workbench")


def render_comparison(rows, out):
    style()
    count, rows = len(rows), rows[:48]
    height = max(4.4, .42 * len(rows) + 2.3)
    fig, ax = plt.subplots(figsize=(12, height))
    fig.subplots_adjust(left=.29, right=.90, top=.80, bottom=.15)
    fig.text(.05, .93, "FIXTURE / COMPARISON", fontsize=24, weight="bold")
    fig.text(.05, .875, "Identical SI scenarios; each variant solves its own bounded contact LP.", fontsize=11, color=MUTED)
    labels = [label(r["variant"], 34) + " / " + label(r["case"], 18) for r in rows]
    factors = [r["load_factor"] if r["load_factor"] is not None else 0 for r in rows]
    colors = [TEAL if r["status"] == "feasible" else RED for r in rows]
    ax.barh(np.arange(len(rows)), factors, color=colors, height=.55)
    ax.set_yticks(np.arange(len(rows)), labels, fontsize=10)
    ax.invert_yaxis()
    ax.axvline(1, color=OCHRE, linestyle="--", lw=1.4, label="requested magnitude")
    maximum = max(1.0, *factors)
    for i, row in enumerate(rows):
        value = f"{factors[i]:.3f}" if row["load_factor"] is not None else row["load_factor_status"]
        ax.text(factors[i] + maximum * .025, i, value, va="center", fontsize=10, color=colors[i])
    ax.set_xlim(0, maximum * 1.30)
    ax.set_xlabel("Largest multiplier of the complete external wrench")
    ax.grid(axis="x", color=GRID, alpha=.7)
    ax.set_axisbelow(True)
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    foot = "Teal = nominal load feasible; vermilion = failure/unverified. Model capacity is not a certified safety factor."
    if count > len(rows):
        foot += f"\nShowing first {len(rows)} of {count} rows; complete results in CSV/JSON."
    fig.text(.05, .04, foot, fontsize=9, color=MUTED)
    save(fig, out, "comparison")


def render_scan(rows, parameter, out):
    style()
    rows = sorted(rows, key=lambda r: r["value"])
    fig, ax = plt.subplots(figsize=(11, 5.5))
    fig.subplots_adjust(left=.1, right=.94, top=.79, bottom=.17)
    fig.text(.06, .92, "FIXTURE / PARAMETER SCAN", fontsize=23, weight="bold")
    fig.text(.06, .855, "Each point is solved independently; red markers at y=0 denote failure, not zero force.", fontsize=11, color=MUTED)
    ax.plot([r["value"] for r in rows], [r["total_normal_n"] if r["status"] == "feasible" else np.nan for r in rows], color=TEAL, lw=2, marker="o")
    bad = [(r["value"], 0) for r in rows if r["status"] != "feasible"]
    if bad:
        ax.scatter(*zip(*bad), color=RED, marker="x", s=70, label="infeasible or unverified")
        ax.legend(frameon=False)
    ax.set_xlabel(parameter)
    ax.set_ylabel("Minimum total normal force [N]")
    ax.grid(color=GRID, alpha=.7)
    fig.text(.06, .05, "See scan.csv and scan.json for exact sampled values, capacities and failure witnesses.", fontsize=9, color=MUTED)
    save(fig, out, "scan")
