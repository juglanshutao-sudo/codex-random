"""Integer arithmetic experiment, independent of V1 file readers."""
D = 29
size = 4 ** D
total = 12 * size


def decompose(lo, hi):
    while lo < hi:
        stride = 1
        while stride < size and lo % (stride * 4) == 0 and lo + stride * 4 <= hi:
            stride *= 4
        yield D - (stride.bit_length() - 1) // 2, lo // stride
        lo += stride


for name, lo, hi in [('first face', 0, size), ('last face', total-size, total),
                     ('all except last finest pixel', 0, total-1),
                     ('cross-face', size-1, size+1), ('last pixel', total-1, total)]:
    cells = list(decompose(lo, hi))
    assert sum(4**(D-d) for d, i in cells) == hi-lo
    print(name, 'block_count', len(cells), 'length', hi-lo, 'first_last', cells[0], cells[-1])
for order in range(30):
    for pixel in (0, 12*4**order-1):
        uniq = 4**(order+1)+pixel
        decoded = (uniq.bit_length()-3)//2
        assert (decoded, uniq-4**(decoded+1)) == (order, pixel)
assert set(decompose(0, size//4)) | set(decompose(0, size//4)) == {(1, 0)}
print('60 first/last NUNIQ roundtrips; duplicate case passed')
