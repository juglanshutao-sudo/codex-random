"""最小实验：显示内存的两个单元都指向槽 0。"""
import json

old = [4, 14, 31, 4, 4, 4, 0, 0]
new = [4, 4, 4, 31, 14, 4, 0, 0]
slots = [old, None]
cells = [0, 0]
before = [slots[i] for i in cells]
slots[0] = new
unsafe = [slots[i] for i in cells]
slots[0] = old
slots[1] = new
cells[0] = 1
safe = [slots[i] for i in cells]
assert unsafe == [new, new] and safe == [new, old]
print(json.dumps(dict(before=before, overwrite=unsafe, relocate=safe,
                      unwanted_cell_changes=[1, 0]), indent=2))
