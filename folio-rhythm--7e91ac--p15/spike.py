"""Check that a glide squares to one translation on an asymmetric point."""
def glide(x, y, period):
    return x + period / 2, -y

if __name__ == "__main__":
    start = (3, 7)
    once = glide(*start, 24)
    twice = glide(*once, 24)
    assert twice == (27, 7)
    print(f"{start} -> {once} -> {twice}; horizontal period = {twice[0]-start[0]} mm")
