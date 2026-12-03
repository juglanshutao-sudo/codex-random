"""Independent interpreter for the visible window of a 5×8 HD44780."""
from dataclasses import dataclass

SPACE = 32
EMPTY = (0,) * 8
FORMAT = "glyph-lease/1"


def integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def dimensions(obj):
    if not isinstance(obj, dict):
        raise ValueError("根节点须为对象")
    w, h = obj.get("width"), obj.get("height")
    if not integer(h, 1, 4) or h == 3 or not integer(w, 1, 20 if h == 4 else 40):
        raise ValueError("单控制器支持 1 或 2 行 × 1–40 列，以及 4 行 × 1–20 列")
    return w, h


def bitmap(value):
    if not isinstance(value, list) or len(value) != 8 or not all(integer(v, 0, 31) for v in value):
        raise ValueError("点阵需要 8 个 0–31 的整数")
    return tuple(value)


@dataclass(frozen=True)
class Snapshot:
    ms: int
    pixels: tuple
    codes: tuple
    slot_rows: tuple
    end_pc: int


def replay(program):
    w, h = dimensions(program)
    ops = program.get("ops")
    if program.get("format") != FORMAT or not isinstance(ops, list) or not ops:
        raise ValueError("需要 glyph-lease/1 指令流和非空 ops")
    cgram = [None] * 8
    ddram = [SPACE] * (w * h)
    frames, hazards = [], []
    for pc, op in enumerate(ops):
        try:
            if not isinstance(op, list) or not op:
                raise ValueError("需要指令数组")
            match op:
                case ["LOAD", slot, rows] if integer(slot, 0, 7):
                    bits = bitmap(rows)
                    if cgram[slot] != bits and slot in ddram:
                        hazards.append({"pc": pc, "slot": slot,
                                        "cells": [divmod(i, w) for i, code in enumerate(ddram) if code == slot]})
                    cgram[slot] = bits
                case ["CELL", row, col, code] if integer(row, 0, h-1) and integer(col, 0, w-1):
                    if not (integer(code, 0, 7) or integer(code, SPACE, SPACE)):
                        raise ValueError("字符码限于槽 0–7 或空格 32")
                    if code != SPACE and cgram[code] is None:
                        raise ValueError("CELL 引用了未定义的槽")
                    ddram[row*w + col] = code
                case ["WAIT", ms] if integer(ms, 1, 65535):
                    pixels = tuple(EMPTY if code == SPACE else cgram[code] for code in ddram)
                    frames.append(Snapshot(ms, pixels, tuple(ddram), tuple(cgram), pc))
                case _:
                    raise ValueError("未知指令、参数个数或取值错误")
        except ValueError as exc:
            raise ValueError(f"ops[{pc}] {exc}") from exc
    if ops[-1][0] != "WAIT":
        raise ValueError("最后一条指令必须是 WAIT")
    return frames, hazards
