"""V0 external oracle. Run with installed Astropy, no project imports."""
import json
import astropy
import astropy.units as u
import numpy
from astropy.constants import c

rows = []
for name in ('radio', 'optical', 'relativistic'):
    eq = getattr(u, 'doppler_' + name)(100 * u.GHz)
    v = (90 * u.GHz).to_value(u.km / u.s, equivalencies=eq)
    freq = sorted((b * c).to_value(u.GHz, equivalencies=eq) for b in (0.10, 0.11))
    rows.append(dict(convention=name, v90_km_s=v, bounds_ghz=freq))
print(json.dumps(dict(astropy=astropy.__version__, numpy=numpy.__version__, rows=rows), indent=2))
