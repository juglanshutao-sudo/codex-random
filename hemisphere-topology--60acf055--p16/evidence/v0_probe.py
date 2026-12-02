"""Five-panel seam experiment. Exhaustive choices are feasible at this scale."""
from collections import Counter
from itertools import product


def panels(twist):
    faces = [[2*i, 2*i+2, 2*i+3, 2*i+1] for i in range(4)]
    return faces + [[8, int(twist), int(not twist), 9]]


def edges(faces):
    return [(p, q) for face in faces for p, q in zip(face, face[1:] + face[:1])]


def maximum_incidence(faces):
    return max(Counter(tuple(sorted(edge)) for edge in edges(faces)).values())


def solutions(faces):
    count = 0
    for bits in product((0, 1), repeat=len(faces)):
        oriented = [face[::-1] if bit else face for bit, face in zip(bits, faces)]
        if max(Counter(edges(oriented)).values()) == 1:
            count += 1
    return count


if __name__ == '__main__':
    for name, faces, expected in [('untwisted', panels(False), 2),
                                  ('half-twist', panels(True), 0)]:
        count = solutions(faces)
        print(name, 'maximum edge incidence', maximum_incidence(faces),
              'consistent windings among 32 assignments', count)
        assert count == expected
    bow = [[0, 1, 2], [0, 3, 4]]
    print('bow-tie', 'maximum edge incidence', maximum_incidence(bow),
          'corners at vertex 0', [(f[-1], f[1]) for f in bow])
