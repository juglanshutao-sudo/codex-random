"""Offline demonstration on the literal first 16,384 CAMRAS spectra."""
import argparse
import hashlib
import lzma
import tempfile
from pathlib import Path
from pulsefold import main


def demo(out):
    here=Path(__file__).resolve().parent
    data=lzma.decompress((here/"examples/B0329+54-prefix.fil.xz").read_bytes())
    expected=(here/"examples/prefix.sha256").read_text().split()[0]
    if hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError("Bundled data failed SHA-256")
    with tempfile.TemporaryDirectory() as tmp:
        fil=Path(tmp)/"B0329+54-prefix.fil"
        fil.write_bytes(data)
        main([str(fil),"--period",".714468290759","--dms","0,20,26.8644275665,34",
              "--focus","26.8644275665","--off",".05,.40","--out",str(out)])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    demo(p.parse_args().out)
