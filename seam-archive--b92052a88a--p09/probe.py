"""V0 experiment: can reversing the same strip change who should claim a core?"""
from itertools import permutations

def contacts(core, price):
    return 1 + sum(price.get(core[i:i+2], 0) for i in range(len(core) - 1))

if __name__ == "__main__":
    amber = {"RS":3, "SC":2, "CR":2}
    blue = {k[::-1]:v for k,v in amber.items()}
    print("left/right bases, strip, orientation, cores, Amber values, Blue values")
    for strip in ("RS","SR"):
        cores = tuple(a + b for a, b in zip("RS", strip))
        print("RS RS",strip,*cores,[contacts(x,amber) for x in cores],[contacts(x,blue) for x in cores])
    print("three-layer ordered specimens (points include 1 per specimen)")
    for p in permutations("RSC"):
        core = "".join(p)
        print(core, contacts(core,amber), contacts(core,blue))
