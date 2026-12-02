"""Offline timing for one periodic quad lattice, using just the topology API."""
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from surface import analyze


def run(w=128,h=96):
    def at(i,j):
        return i%w + w*(j%h)
    faces = [[at(i,j),at(i+1,j),at(i+1,j+1),at(i,j+1)] for i in range(w) for j in range(h)]
    start = perf_counter()
    c, = analyze(faces)['components']
    elapsed = perf_counter()-start
    assert (c['V'],c['E'],c['F'],c['chi'],c['genus'])==(w*h,2*w*h,w*h,0,1)
    print(f'Python {sys.version.split()[0]}, {w} x {h}, {4*len(faces)} halfedges, '
          f'V/E/F={c["V"]}/{c["E"]}/{c["F"]}, genus={c["genus"]}, elapsed={elapsed:.3f}s')


if __name__=='__main__':
    run()
