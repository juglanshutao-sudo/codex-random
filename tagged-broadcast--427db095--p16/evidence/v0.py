"""Small isolated writeback falsification probe. Run before the scheduler."""
def replay(guard):
    value, owner = 0, "I3"
    left = "I1"
    for tag, result in (("I3", 9), ("I1", 6)):
        if tag == left:
            left = result
        if not guard or owner == tag:
            value, owner = result, None
        print(f"guard={guard} bus={tag}:{result} R1={value} left={left}")
    return value, left

if __name__ == "__main__":
    assert replay(True) == (9, 6)
    assert replay(False) == (6, 6)
