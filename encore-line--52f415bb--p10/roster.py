"""Printed deck. Each pair gives opening, encore."""
from typing import NamedTuple

class Singer(NamedTuple):
    name: str
    opening: str
    encore: str

CAST = {
    'A': Singer('阿岚', 'B', 'R'), 'B': Singer('白石', 'R', 'D'),
    'C': Singer('初九', 'D', 'B'), 'D': Singer('冬青', 'B', 'D'),
    'E': Singer('尔雅', 'R', 'B'), 'F': Singer('拂晓', 'D', 'R'),
    'G': Singer('谷雨', 'B', 'R'), 'H': Singer('海棠', 'D', 'B'),
}
VOICE = {'B': '铃', 'D': '鼓', 'R': '簧'}

class Bill(NamedTuple):
    title: str
    order: str
    solo: str
    duet: str | None

BILLS = {
    '01': Bill('街角试音', 'ABCDE', 'A', None),
    '02': Bill('午后排练', 'ABCDE', 'B', None),
    '03': Bill('最后一盏灯', 'ABCDE', 'D', None),
    '04': Bill('集市开场', 'HABFD', 'A', None),
    '05': Bill('远桌来信', 'ABCDEFGH', 'A', 'BE'),
    '06': Bill('跨街呼应', 'BCDEFGHA', 'B', 'DG'),
    '07': Bill('合奏留声', 'EDHGABCF', 'G', 'AF'),
    '08': Bill('午夜终场', 'ABCDEFGH', 'C', 'FH'),
}
