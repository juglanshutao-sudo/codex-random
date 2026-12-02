"""Independent oracle comparison; see README for optional dependencies."""
from io import BytesIO
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import scipy
from scipy import ndimage
import skimage
from skimage.morphology import thin as sk_thin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from thinwitness import decode, thin


def picture(flat):
    return decode(f"P1\n{flat.shape[1]} {flat.shape[0]}\n".encode() +
                  bytes(48+int(v) for v in flat.flat))


def independent_components_and_holes(binary):
    _, objects = ndimage.label(binary,np.ones((3,3),dtype=bool))
    white = ~np.pad(binary,1,constant_values=False)
    _, complement = ndimage.label(white,ndimage.generate_binary_structure(2,1))
    return objects, complement-1


def compare(binary):
    im = picture(binary)
    trace = thin(im)
    # Pillow interprets black as zero, so invert for the reference.
    with Image.open(BytesIO(im.pbm())) as decoded:
        out = ~np.asarray(decoded).astype(bool)
    raw = sk_thin(binary)
    aligned = sk_thin(binary[::-1,::-1])[::-1,::-1]
    state = binary.copy()
    for phase in trace["steps"]:
        for y,x0,x1 in phase["runs"]:
            assert state[y,x0:x1].all()
            state[y,x0:x1] = False
        counts = independent_components_and_holes(state)
        assert counts == (phase["after"]["components"],phase["after"]["holes"])
        assert counts == (trace["before"]["components"],trace["before"]["holes"])
    assert np.array_equal(out,state)
    assert np.array_equal(out,aligned)
    return int(np.count_nonzero(raw != out)), len(trace["steps"])


def main():
    print(f"numpy={np.__version__} scipy={scipy.__version__} Pillow={Image.__version__} scikit-image={skimage.__version__}")
    exact = phases = 0
    for mask in range(512):
        bits = np.array([(mask>>i)&1 for i in range(9)],dtype=bool).reshape(3,3)
        delta,count = compare(bits)
        exact += delta == 0
        phases += count
    print(f"exhaustive 3x3: direct exact {exact}/512; rotated reference 512/512; SciPy dual counts in {phases} phases")
    rng = np.random.default_rng(20261201)
    exact = phases = 0
    for i in range(64):
        density = (0.15,0.35,0.65,0.85)[i%4]
        binary = rng.random((23,31)) < density
        delta,count = compare(binary)
        exact += delta == 0
        phases += count
    print(f"seed=20261201, 64 random 23x31 masks: direct exact {exact}/64; rotated reference 64/64; SciPy dual counts in {phases} phases")
    im = decode((ROOT/"examples/typeproof.pbm").read_bytes())
    arr = np.array([[im.pixels[i] for i in row] for row in im.rows()],dtype=bool)
    delta, count = compare(arr)
    print(f"original 21x11 typeproof: direct differing pixels {delta}; rotated reference differing pixels 0; {count} phases")


if __name__ == "__main__":
    main()
