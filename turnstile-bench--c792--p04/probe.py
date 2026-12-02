"""Independent arithmetic checks used before constructing the benchmark."""
from fractions import Fraction
from itertools import cycle, islice


def first_cycle(word, phase, chips):
    symbols = cycle(word)
    return "".join(islice(symbols, phase, phase + chips))


def main():
    expected = {"LLRR": "LLRRLL", "LRLR": "LRLRLR"}
    for word, prefix in expected.items():
        observed = first_cycle(word, 0, 6)
        assert observed == prefix
        print(f"{word}: phase 0, first six sinks {observed}")

    # S goes to L or G; G tries a fair independent 1/64 exit to R each visit.
    expected_steps_at_g = Fraction(1, 1 - Fraction(63, 64))
    unfinished = Fraction(1, 2) * Fraction(63, 64) ** 15
    assert expected_steps_at_g == 64 and unfinished > Fraction(1, 4)
    print(f"gate: E[T | start G]={expected_steps_at_g}")
    print(f"gate: exact P(no absorption after 16 edge moves)={float(unfinished):.8f}")
    print("zero-phase rotor: S→G then 15 self-loops; completed=0")


if __name__ == "__main__":
    main()
