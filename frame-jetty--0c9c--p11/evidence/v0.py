"""Construct two known wire encodings independently, and probe the disputed boundary."""
def unpack(body):
    pieces = []
    while body:
        code = body[0]
        if code == 0 or code > len(body):
            raise ValueError("invalid block")
        pieces.append(body[1:code])
        body = body[code:]
        if code < 255 and body:
            pieces.append(b'\0')
    return b''.join(pieces)

run = bytes(range(1,255))
for suffix, expected in [(b'',run),(b'\1',run),(b'\1\1',run+b'\0')]:
    wire = b'\xff'+run+suffix
    assert unpack(wire) == expected
    print("encoded",len(wire),"decoded",len(expected),"final byte",expected[-1])
