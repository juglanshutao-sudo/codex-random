"""V0 independent four-line benchmark, using rounded textbook molar masses."""
import json

masses = {
    "K2O": 40 * .17, "CaO": 20 * .561,
    "Al2O3": 40 * .183 + 10 * .402,
    "SiO2": 40 * .648 + 30 + 10 * .473,
}
mw = {"K2O": 94.2, "CaO": 56.1, "Al2O3": 102, "SiO2": 60.1}
moles = {k: m / mw[k] for k, m in masses.items()}
flux = moles["K2O"] + moles["CaO"]
published = {"K2O": .26, "CaO": .74, "Al2O3": .41, "SiO2": 3.71}
errors = {k: round(moles[k] / flux - published[k], 6) for k in published}
print(json.dumps({"source": "https://help.glazy.org/concepts/analyses",
                  "grams": masses, "flux_mol": flux, "published_umf": published,
                  "umf_minus_published": errors}, indent=2))
assert max(map(abs, errors.values())) <= .02
