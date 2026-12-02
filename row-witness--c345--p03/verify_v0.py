"""Fixed, manually derived vectors from the PNG scanline definitions."""
from rowwitness import apply_filter, undo_filter

row = bytes([250, 4, 254])
prior = bytes([2, 255, 250])
# At x=1, average predictor is floor((250+255)/2)=252, not 124.
expected = [
    [250, 4, 254], [250, 10, 250], [248, 5, 4],
    [249, 8, 127], [248, 5, 250]
]
for mode, want in enumerate(expected):
    filtered = apply_filter(row, prior, mode)
    assert list(filtered) == want, (mode, list(filtered), want)
    assert undo_filter(filtered, prior, mode) == row
print("V0: 5 manually derived filters and 5 inverse vectors passed")
