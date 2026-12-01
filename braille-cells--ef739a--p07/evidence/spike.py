"""V0: exhaust the six-bit code space and cross two sheet boundaries."""
from unicodedata import name

width, height = 19, 26
page_cols, page_rows = 5, 3
dots = {(x, y) for y in range(height) for x in range(width)
        if ((x // 2 + 9 * (y // 3)) % 64) & (1 << ((x % 2) * 3 + (y % 3)))}
pages = []
for top in range(0, height, 3 * page_rows):
    for left in range(0, width, 2 * page_cols):
        rows = []
        for cy in range(page_rows):
            row = ""
            for cx in range(page_cols):
                mask = sum(1 << (dx * 3 + dy) for dx in range(2) for dy in range(3)
                           if (left + 2 * cx + dx, top + 3 * cy + dy) in dots)
                row += chr(0x2800 + mask)
            rows.append(row)
        pages.append(rows)

back = set()
for i, page in enumerate(pages):
    for y, row in enumerate(page):
        for x, ch in enumerate(row):
            if ch == "⠀":
                continue
            for digit in name(ch).split("-")[-1]:
                dx, dy = dict(zip("123456", [(0,0),(0,1),(0,2),(1,0),(1,1),(1,2)]))[digit]
                back.add(((i % 2 * page_cols + x) * 2 + dx, (i // 2 * page_rows + y) * 3 + dy))
patterns = {ch for page in pages for row in page for ch in row}
print(f"{len(pages)} pages, {len(patterns)} distinct cells, {len(dots)} dots, {len(back ^ dots)} misplaced")
assert len(pages) == 6 and back == dots
assert {name(chr(0x2800 + mask)) for mask in range(64)} == {name(ch) for ch in patterns}
