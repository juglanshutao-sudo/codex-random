"""Manually assembled 17-pixel row, 2 color planes, explicit opaque mask."""
planes = [bytes.fromhex(s) for s in ("5555ffff", "33337fff", "ff0080ff")]
width = 17
indices, mask = [], []
for x in range(width):
    bits = [(int.from_bytes(row, "big") >> (31 - x)) & 1 for row in planes]
    indices.append(bits[0] | bits[1] << 1)
    mask.append(bits[2])
assert indices == [0, 1, 2, 3] * 4 + [1]
assert mask == [1] * 8 + [0] * 8 + [1]
print("word-aligned plane bytes =", (width+15)//16*2)
print("indices =", indices)
print("opaque =", mask, "visible pixels =", sum(mask))
