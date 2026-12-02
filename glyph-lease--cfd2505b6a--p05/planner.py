"""Frame compiler; input cells are glyph names or null (ROM space)."""
from bisect import bisect_right
from collections import defaultdict

from machine import EMPTY, FORMAT, SPACE, bitmap, dimensions, integer


def read_scene(scene):
    w, h = dimensions(scene)
    raw = scene.get("glyphs")
    if not isinstance(raw, dict):
        raise ValueError("glyphs 须为名称到点阵的对象")
    glyphs = {}
    for name, rows in raw.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("字模名须为非空字符串")
        try:
            glyphs[name] = bitmap(rows)
        except ValueError as exc:
            raise ValueError(f"glyphs[{name!r}] {exc}") from exc
    raw_frames = scene.get("frames")
    if not isinstance(raw_frames, list) or not raw_frames:
        raise ValueError("至少需要一帧")
    frames = []
    for n, frame in enumerate(raw_frames, 1):
        if not isinstance(frame, dict) or not integer(frame.get("ms"), 1, 65535):
            raise ValueError(f"第 {n} 帧 ms 须为 1–65535 整数")
        rows = frame.get("cells")
        if not isinstance(rows, list) or len(rows) != h:
            raise ValueError(f"第 {n} 帧需要 {h} 行")
        cells, use = [], defaultdict(lambda: defaultdict(list))
        for r, row in enumerate(rows):
            if not isinstance(row, list) or len(row) != w:
                raise ValueError(f"第 {n} 帧第 {r+1} 行需要 {w} 格")
            for c, name in enumerate(row):
                if name is None:
                    bits = EMPTY
                elif isinstance(name, str) and name in glyphs:
                    bits = glyphs[name]
                else:
                    raise ValueError(f"第 {n} 帧 ({r+1},{c+1}) 未知字模 {name!r}")
                cells.append(bits)
                if bits != EMPTY:
                    use[bits][name].append(f"{r+1},{c+1}")
        if len(use) > 8:
            groups = [" = ".join(f"{name}@{'/'.join(coords)}" for name, coords in names.items())
                      for names in use.values()]
            raise ValueError(f"第 {n} 帧需要 {len(groups)} 种不同点阵，只有 8 槽。名称@行,列（从 1 起）：" + "；".join(groups))
        frames.append((frame["ms"], tuple(cells), tuple(use)))
    return w, h, frames


def compile_scene(scene):
    w, h, frames = read_scene(scene)
    uses = defaultdict(list)
    for n, (_, _, needed) in enumerate(frames):
        for glyph in needed:
            uses[glyph].append(n)

    slots = [None] * 8
    cells = [SPACE] * (w*h)
    stats = dict(loads=0, frame_reload_loads=0, resident_hits=0, cell_writes=0, guard_blanks=0)
    ops = []

    def write_cell(i, code):
        row, col = divmod(i, w)
        ops.append(["CELL", row, col, code])
        stats["cell_writes"] += 1
        cells[i] = code

    for n, (ms, target, needed) in enumerate(frames):
        stats["frame_reload_loads"] += len(needed)
        protected = set(needed)
        for glyph in needed:
            if glyph in slots:
                stats["resident_hits"] += 1
                continue
            # Empty first, then farthest next use. On ties evacuate fewer cells.
            def eviction_key(slot):
                old = slots[slot]
                when = uses.get(old, ())
                k = bisect_right(when, n)
                future = when[k] if k < len(when) else len(frames)
                return old is None, future, -cells.count(slot), -slot

            slot = max((s for s in range(8) if slots[s] not in protected), key=eviction_key)
            for i, code in enumerate(cells):
                if code == slot:
                    write_cell(i, SPACE)
                    stats["guard_blanks"] += 1
            ops.append(["LOAD", slot, list(glyph)])
            stats["loads"] += 1
            slots[slot] = glyph
        for i, glyph in enumerate(target):
            code = SPACE if glyph == EMPTY else slots.index(glyph)
            if cells[i] != code:
                write_cell(i, code)
        ops.append(["WAIT", ms])
    return {"format": FORMAT, "width": w, "height": h, "ops": ops, "stats": stats}


def verify(scene, program, snapshots, hazards):
    w, h, targets = read_scene(scene)
    if (w, h) != dimensions(program):
        raise ValueError("指令流和源场景尺寸不同")
    if hazards:
        raise ValueError(f"发现 {len(hazards)} 次可见槽覆写；第一次 {hazards[0]}")
    if len(targets) != len(snapshots):
        raise ValueError("帧数不同")
    for n, ((ms, target, _), snap) in enumerate(zip(targets, snapshots), 1):
        if ms != snap.ms:
            raise ValueError(f"第 {n} 帧时长不同")
        for i, (want, got) in enumerate(zip(target, snap.pixels)):
            if want != got:
                row, col = divmod(i, w)
                raise ValueError(f"第 {n} 帧 ({row+1},{col+1}) 重放点阵不符")
