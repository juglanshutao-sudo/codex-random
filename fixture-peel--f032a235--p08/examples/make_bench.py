"""Build synthetic measurements using six wave equations and an upstream two-port.
Run from the project root. Uses no fixture-peel implementation code.
"""
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent / "bench"


def emit(name, frequencies, matrices, note):
    with (HERE / name).open("w", encoding="ascii") as out:
        print("! " + note, "# Hz S RI R 50", sep="\n", file=out)
        for f, m in zip(frequencies, matrices):
            vals = [part for z in m.T.flat for part in (z.real,z.imag)]
            print(f"{f:.0f}", *(f"{n:.17g}" for n in vals), file=out)


def observe(left, dut, right):
    # Outgoing b = S a. At internal interfaces, incoming waves equal the
    # opposite outgoing waves. Excite each exterior port with one unit wave.
    s = np.zeros((6,6), dtype=complex)
    for i, device in zip((0,2,4), (left,dut,right)):
        s[i:i+2,i:i+2] = device
    link = np.zeros((6,6))
    link[1,2] = link[2,1] = link[3,4] = link[4,3] = 1
    b = np.linalg.solve(np.eye(6)-s@link, s[:,[0,5]])
    return b[[0,5],:]


def main():
    rows = np.loadtxt(HERE/"ind.s2p", comments=("#","!"))
    freq = rows[:,0]
    gold, reversed_right, measured = [], [], []
    for f, *pairs in rows:
        mag, phi = np.array(pairs).reshape(4,2).T
        left = (mag*np.exp(1j*np.deg2rad(phi))).reshape(2,2).T
        t = f*1e-10
        right = np.array([[.12+.03j*t, .63*np.exp(-.55j*t)],
                          [.78*np.exp(-.7j*t), -.17+.04j*t]])
        dut = np.array([[.18*np.exp(.3j*t), .22*np.exp(-.5j*t)],
                        [.64*np.exp(-1.2j*t), -.09j*t]])
        reversed_right.append(right[::-1,::-1])
        gold.append(dut)
        measured.append(observe(left,dut,right))
    emit("right.s2p",freq,reversed_right,"Synthetic asymmetric fixture, file port 1 on VNA side.")
    emit("measured.s2p",freq,measured,"Synthetic external response from six-port wave equations.")
    emit("expected.s2p",freq,gold,"Original analytic DUT before embedding.")


if __name__ == "__main__":
    main()
