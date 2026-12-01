"""Minimal feasibility oracle for ordered candidates with residuals in metres."""
import itertools

candidates = [[(0,0),(22,2)],[(10,1),(12,0)],[(7,0),(15,1)],[(2,1),(20,0)]]
print("nearest", [min(row, key=lambda item: item[1]) for row in candidates])
print("ordered", min((sum(r*r for _,r in seq),seq)
                     for seq in itertools.product(*candidates)
                     if all(a[0] <= b[0] for a,b in zip(seq,seq[1:]))))
