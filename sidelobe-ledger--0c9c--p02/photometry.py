"""Refit real point-source fluxes at fixed, blindly extracted positions."""
import numpy as np

from imaging import N, score


def fit_catalog(uv, observed, catalog):
    coords = [pos for pos, _ in catalog]
    if not coords:
        return [], 0, None
    phase = np.exp(-2j*np.pi/N * (uv @ np.asarray(coords).T))
    design = np.vstack((phase.real,phase.imag))
    target = np.concatenate((observed.real,observed.imag))
    coef, _, rank, singular = np.linalg.lstsq(design,target,rcond=1e-12)
    if rank != len(coords):
        return None, int(rank), None
    condition = float(singular[0]/singular[-1])
    return list(zip(coords,map(float,coef))), int(rank), condition


def diagnose(data):
    uv,truth,_,_,_,catalogs,observed = data
    fluxes = [1.,.21][:len(truth)]
    rows=[]
    for method,catalog in catalogs.items():
        fitted,rank,condition=fit_catalog(uv,observed,catalog)
        original,_=score(truth,fluxes,catalog)
        refit=score(truth,fluxes,fitted)[0] if fitted is not None else None
        for i,flux in enumerate(fluxes):
            hit,peak,offset=original[i]
            fitted_flux = refit[i][1] if refit is not None else None
            rows.append(dict(method=method,source=i,hit=int(hit),
                             peak_flux=peak,fit_flux=fitted_flux if fitted_flux is not None else "",
                             peak_error=abs(peak-flux),
                             fit_error=abs(fitted_flux-flux) if fitted_flux is not None else "",
                             assigned_distance=offset if hit else "",candidate_count=len(catalog),
                             rank=rank,condition=condition if condition is not None else ""))
    return rows
