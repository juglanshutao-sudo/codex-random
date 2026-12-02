"""V0: falsify sequential evaluation of a loop's paired phi nodes."""
def run(a, b, turns, parallel):
    for _ in range(turns):
        if parallel:
            a, b = b, a
        else:
            a = b
            b = a
    return a, b


if __name__ == "__main__":
    for turns in range(4):
        expected = (2, 7) if turns % 2 == 0 else (7, 2)
        synchronous = run(2, 7, turns, True)
        sequential = run(2, 7, turns, False)
        assert synchronous == expected
        assert (sequential == expected) == (turns == 0)
        print(f"turns={turns} oracle={expected} parallel={synchronous} sequential={sequential}")
