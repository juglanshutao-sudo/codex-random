"""Independent arithmetic spike; sample digit bytes are archival test data."""
from tracemalloc import start, get_traced_memory


def reconstruct(rows):
    output = {}
    base, mode = 0, 'linear'
    for kind, offset, data in rows:
        if kind in (2, 4):
            mode = 'segment' if kind == 2 else 'linear'
            base = int.from_bytes(data, 'big') << (4 if kind == 2 else 16)
        else:
            for i, value in enumerate(data):
                relative = offset + i
                address = (base + relative) % (2**32) if mode == 'linear' else base + relative % 65536
                output.setdefault(address, []).append(value)
    return output


start()
rows = [(2, 0, b'\x10\x00'), (0, 65535, b'AB'), (4, 0, b'\xff\xff'),
        (0, 65535, b'XY'), (4, 0, b'\x00\x01'), (0, 0, b'C')]
cells = reconstruct(rows)
assert cells == {0x1ffff: [65], 0x10000: [66, 67], 0xffffffff: [88], 0: [89]}
peak = get_traced_memory()[1]
assert peak < 64 * 1024
print('physical-address contributors')
for address, values in sorted(cells.items()):
    print(f'{address:08X} {bytes(values).hex()}')
print(f'4 occupied addresses across 4 GiB; traced peak {peak} bytes; ceiling 65536')
