"""Transcription of the physical cut sheet. Source is the raster of printed book page 6."""
stamps = [
    ('Rack', 'F4 D5 B6 H7 C8 F8 H8', 3),
    ('Spindle', 'F2 C3 H3 D5 E8 H8 H9', 1),
    ('Pan', 'A2 B2 G2 H3 B5 D6 H6', 2),
    ('Gull', 'C4 G4 E5 B6 E7 E8', 0),
]
bed = set()
for name, entries, turns in stamps:
    layer = set()
    for col, row in entries.split():
        x, y = ord(col) - ord('A'), int(row) - 1
        for _ in range(turns):
            x, y = 8-y, x
        layer.add((x,y))
    bed.update(layer)
    print(name, turns, 'clockwise quarter turns')
for y in range(9):
    print(''.join('#' if (x,y) in bed else '.' for x in range(9)))
