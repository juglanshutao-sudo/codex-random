"""Optional V0 reference experiment; only this probe needs scikit-learn."""
from pathlib import Path
from sklearn import __version__
from sklearn.externals import _arff

source = Path(__file__).with_name("probe.arff").read_text(encoding="utf-8")
print(f"scikit-learn {__version__}, vendored liac-arff {_arff.__version__}")
for name in ("DENSE", "LOD", "COO"):
    for ordinal in (False, True):
        try:
            parsed = _arff.loads(source, encode_nominal=ordinal, return_type=getattr(_arff, name))
            print(name, f"ordinals={ordinal}", repr(parsed["data"]))
        except ValueError as err:
            print(name, f"ordinals={ordinal}", type(err).__name__, str(err))
