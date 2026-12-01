"""Post-registration diagnostics for tail size and the straight-line limit."""
import math

import numpy as np
from scipy.optimize import least_squares


def tail_resampling(rows, resamples=10000, seed=43102):
    cell = [r for r in rows if r["frame"] == "origin" and r["span"] == 10 and r["sigma"] == .01]
    errors = []
    for method in ("kasa", "geometric"):
        pairs = sorted((r for r in cell if r["method"] == method), key=lambda r: r["rep"])
        if [r["rep"] for r in pairs] != list(range(96)) or any(r["status"] != "ok" for r in pairs):
            raise ValueError("H3 sensitivity requires the complete 96 finite paired replicates")
        errors.append(np.abs([r["signed_error"] for r in pairs]))
    idx = np.random.Generator(np.random.PCG64(seed)).integers(0, 96, (resamples, 96))
    rank_index = math.ceil(.95 * 96) - 1
    sampled = [np.partition(x[idx], rank_index, axis=1)[:, rank_index] for x in errors]
    differences = sampled[1] - sampled[0]
    ordered = list(map(np.sort, errors))
    neighborhood = [
        dict(rank=rank, kasa_abs_error=ordered[0][rank - 1], geometric_abs_error=ordered[1][rank - 1])
        for rank in range(88, 97)
    ]
    return dict(seed=seed, paired_cloud_resamples=resamples, rank=rank_index + 1,
                positive_differences=int((differences > 0).sum()),
                original_difference=ordered[1][rank_index] - ordered[0][rank_index],
                percentile_2_5=float(np.percentile(differences, 2.5)),
                percentile_50=float(np.median(differences)),
                percentile_97_5=float(np.percentile(differences, 97.5)),
                order_statistics=neighborhood)


def curvature_residual(parameters, centered):
    """Signed orthogonal distance, extended continuously through curvature zero."""
    angle, offset, curvature = parameters
    normal = np.array([np.cos(angle), np.sin(angle)])
    projection = centered @ normal
    b = 1 + curvature * offset
    # Rationalize sign(k) * (distance to circle center − 1/abs(k)).
    numerator = (curvature * np.sum(centered * centered, axis=1)
                 - 2 * b * projection + 2 * offset + curvature * offset**2)
    denominator = np.linalg.norm(curvature * centered - b * normal, axis=1) + 1
    return numerator / denominator


def from_line(points):
    """Fit in a center-free chart, initialized at the orthogonal least-squares line."""
    offset = points - points[0]
    centered = offset - offset.mean(axis=0)
    _, singular_values, normals = np.linalg.svd(centered, full_matrices=False)
    normal = normals[-1]
    angle = math.atan2(normal[1], normal[0])
    opt = least_squares(curvature_residual, [angle, 0., 0.], args=(centered,),
                        method="trf", ftol=1e-13, xtol=1e-13, gtol=1e-13, max_nfev=300)
    k = opt.x[2]
    return dict(tls_line_rms=float(singular_values[-1] / np.sqrt(len(points))),
                curvature_fit_status=int(opt.status), curvature_fit_nfev=int(opt.nfev),
                curvature_fit_radius=float(1 / abs(k)) if k != 0 and opt.success else None,
                curvature_fit_rms=float(np.sqrt(np.mean(opt.fun**2))))


def extreme_cases(rows, translations, sample, sigmas, translations_by_frame):
    finite = [r for r in rows if r["method"] == "geometric" and r["frame"] == "origin" and r["status"] == "ok"]
    error_case = max(finite, key=lambda r: abs(r["signed_error"]))
    moved_case = max((r for r in translations if r["method"] == "geometric" and r["radius_difference"] is not None),
                     key=lambda r: r["radius_difference"])
    diagnostics = []
    for name, case in [("largest_origin_error", error_case), ("largest_translation_difference", moved_case)]:
        cloud = sample(case["span"], sigmas.index(case["sigma"]), case["rep"])
        for frame, center in translations_by_frame.items():
            row = next(r for r in rows if r["method"] == "geometric" and r["frame"] == frame and
                       all(r[k] == case[k] for k in ("span", "sigma", "rep")))
            diagnostics.append(dict(
                case=name, span=case["span"], sigma=case["sigma"], rep=case["rep"], frame=frame,
                primary_radius=row["radius"], primary_rms=row["radial_rms"], jac_condition=row["jac_condition"],
                **from_line(cloud + center),
            ))
    return diagnostics
