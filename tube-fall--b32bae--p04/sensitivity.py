"""Tables for the diameter rounding and shared-scale sensitivity analyses."""
from statistics import median

from falling_ball import band, estimate, shared_scale_bounds


def sensitivity_rows(rows):
    records = []
    for row in rows:
        # Only d²F(d/D)/L relative to its nominal value is used. The length,
        # densities and time below normalize the algebra and cancel in this ratio.
        values = (row["d_mm"], row["D_mm"], 2., 1., 1., 1.)
        nominal = estimate(values)[2]
        shared, other = shared_scale_bounds(values, [0]*6, .01)
        independent = other["independent_same_marginals"]
        r = row["lambda_from_geometry"]
        record = {"printed_lambda": row["lambda"], "d_mm": row["d_mm"], "D_mm": row["D_mm"],
                  "geometry_lambda": r, "printed_group": row["group"], "geometry_group": band(r),
                  "k_measured": row["k"], "stokes_error_pct": row["stokes_error_pct"],
                  "printed_faxen_error_pct": row["faxen_error_pct"],
                  "geometry_faxen_error_pct": row["faxen_error_using_geometry_pct"],
                  "assumed_scale_halfwidth": .01}
        for label, bounds in (("shared", shared), ("independent", independent)):
            for i, side in enumerate(("lo","hi")):
                record[f"{label}_lambda_{side}"] = bounds["lambda"][i] if bounds else None
                record[f"{label}_faxen_mu_ratio_{side}"] = bounds["faxen_Pa_s"][i]/nominal if bounds else None
        if independent:
            lo, hi = independent["faxen_Pa_s"]
            a, b = shared["faxen_Pa_s"]
            record["independent_over_shared_width"] = (hi-lo)/(b-a)
        else:
            record["independent_over_shared_width"] = None
        records.append(record)
    return records


def regroup(records):
    results = []
    for scenario, group_key, error_key in (
        ("printed_lambda", "printed_group", "printed_faxen_error_pct"),
        ("geometry_lambda_fixed_groups", "printed_group", "geometry_faxen_error_pct"),
        ("geometry_lambda_regrouped", "geometry_group", "geometry_faxen_error_pct")
    ):
        for group in ("small", "middle", "strong"):
            subset = [p for p in records if p[group_key] == group]
            results.append({"scenario": scenario, "group": group, "n": len(subset),
                            "printed_row_labels": [p["printed_lambda"] for p in subset],
                            "stokes_median_abs_error_pct": median(abs(p["stokes_error_pct"]) for p in subset),
                            "faxen_median_abs_error_pct": median(abs(p[error_key]) for p in subset),
                            "faxen_abs_error_over_100pct": sum(abs(p[error_key]) > 100 for p in subset)})
    return results


def plot(records, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, ax = plt.subplots(figsize=(8.8,5), dpi=150)
    fig.subplots_adjust(left=.11, right=.97, top=.77, bottom=.27)
    fig.text(.11,.92,"One ruler or three independent scales?", fontsize=20, weight="bold")
    fig.text(.11,.85,"The same ±1% length-scale tolerance applied to d, D and L", fontsize=11)
    ax.axhline(0, color="#aab0ac",lw=.9)
    for p in records:
        x = p["geometry_lambda"]
        if p["independent_faxen_mu_ratio_lo"] is not None:
            changes = [100*(p["independent_faxen_mu_ratio_"+s]-1) for s in ("lo","hi")]
            ax.plot([x,x],changes,color="#c1683c",lw=1.4,marker="_",ms=7)
        changes = [100*(p["shared_faxen_mu_ratio_"+s]-1) for s in ("lo","hi")]
        ax.plot([x,x],changes,color="#00786f",lw=4,solid_capstyle="butt")
    ax.set(xlabel="Nominal diameter ratio d/D from Table 1",ylabel="Change in corrected viscosity (%)")
    ax.grid(axis="y",alpha=.23)
    for side in ("right","top"):
        ax.spines[side].set_visible(False)
    fig.legend([Line2D([0],[0],color="#00786f",lw=4),Line2D([0],[0],color="#c1683c",lw=1.5)],
               ["Shared scale","Independent scales"],frameon=False,ncol=2,
               bbox_to_anchor=(.96,.80),loc="upper right",fontsize=9)
    fig.text(.11,.118,"Sphere and tube diameters come from Phetmatsri et al. (2013).", fontsize=9)
    fig.text(.11,.067,"The ±1% tolerance is hypothetical. Each interval uses the same individual length limits.", fontsize=9)
    fig.savefig(path,facecolor="white",metadata={"Software":"Matplotlib"})
    plt.close(fig)
