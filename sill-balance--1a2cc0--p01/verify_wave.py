"""Check analytic propagation, refinement evidence, and review regressions."""
import csv
from pathlib import Path

import numpy as np

from run import DEFAULT, fine_delta, geometry, zones
from scatter import compare_waves, exact_discharge, mean_pulse, wave_parameters


def main():
    cl, cr, reflection, transmission = wave_parameters(.8)
    assert np.isclose(1 + reflection, transmission)
    assert np.isclose(cl*(1-reflection), cr*transmission)
    assert np.isclose(reflection**2 + cr/cl*transmission**2, 1.)
    edges = np.linspace(0, 10, 65)
    for slope, offset in ((1,-.57), (-1., 8.), (cl/cr, -8.)):
        sample_edges = np.linspace(0.,10.,64*2000+1)
        x = (sample_edges[:-1] + sample_edges[1:])/2
        phi = (slope*x+offset-3.5)/.85
        midpoint = np.where(abs(phi)<1, np.cos(np.pi*phi/2)**2, 0.)
        assert np.max(abs(midpoint.reshape(64,-1).mean(axis=1)-mean_pulse(edges,slope,offset))) < 2e-8
    assert max(abs(exact_discharge(.8,1e-5,0.,64))) < 1e-16
    for height,t,amp in ((1.2,.55,1e-5),(.8,1.,1e-5),(.8,.55,.01)):
        try:
            exact_discharge(height,amp,t,64)
        except ValueError:
            continue
        raise AssertionError("inapplicable analytic benchmark accepted")
    for n in (9, 63, 64):
        record=geometry(dict(DEFAULT,cells=n),4*n)
        assert abs(record["ref_rest_mass_m2"]-record["coarse_rest_mass_m2"]) < 1e-14
    dry=dict(DEFAULT,height=1.2)
    dry_zones=zones(dry, fine_delta(dry,256,8))
    assert dry_zones[0]["peak_abs_q"]>0 and dry_zones[-1]["peak_abs_q"]==0
    frozen = list(csv.DictReader(Path("evidence/v3/wet-step.csv").open()))
    assert len(frozen)==180
    observations=[]
    for n in (256,1024,2048):
        rows,_=compare_waves(.8,1e-5,.55,n)
        for row in rows:
            stored=next(r for r in frozen if float(r["height"])==.8 and float(r["t"])==.55
                        and int(r["cells"])==n and r["method"]==row["method"] and r["region"]==row["region"])
            assert np.isclose(float(stored["relative_profile_error"]),row["relative_profile_error"],rtol=1e-9,atol=1e-10)
        observations.append([r["relative_profile_error"] for r in rows if r["region"]=="downstream"])
    assert observations[0][1]>observations[1][1]>observations[2][1]
    assert observations[2][0]>.29 and observations[2][1]<.021
    print("PASS: wet-interface continuity/energy, analytic integrals vs 2000-point quadrature, zero-time/physical validity limits, odd-grid geometry, exposed sill, fresh nonlinear and linear refinements")


if __name__=="__main__":
    main()
