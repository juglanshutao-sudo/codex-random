"""Check the published purple/green averages against a literal yarn tape."""
tape = 'P' * 34 + 'G' * 34
for width in (135, 136, 137):
    rows = [''.join(tape[(r * width + x) % 68] for x in range(width)) for r in range(4)]
    hits = sum(a == b for low, high in zip(rows, rows[1:]) for a, b in zip(low, high))
    print(f'{width} cast-on, {hits}/{3 * width} vertical matches')
    assert (hits == 3 * width) == (width == 136)
# View the fabric from the front: alternate flat rows return physically.
assert ['ABCD', 'HGFE'] == ['ABCDEFGH'[:4], 'ABCDEFGH'[4:][::-1]]
print('Flat return row: ABCD then HGFE viewed from same side')
