"""运行实验并给出逐边、逐类的可重验判据。"""
from collections import Counter

def bag(*routes):
    return Counter(edge for route in routes for edge in zip(route, route[1:]))

if __name__ == "__main__":
    a = "SABACF"
    b = "SACABF"
    expected = bag(a,b)
    swapped = bag(b,a)
    replaced = bag(a,a)
    assert swapped == expected and set(a) == set(b)
    assert replaced != expected and bag("SABABF")[("A","B")] == 2
    print("whole-leg swap:", swapped == expected)
    print("control-set baseline:", set(a)==set(b))
    print("replacement missing:", sorted((expected-replaced).items()))
    print("replacement extra:", sorted((replaced-expected).items()))
    print("double traverse A→B:", bag("SABABF")[("A","B")])
