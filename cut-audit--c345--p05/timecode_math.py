"""Integer timecode coordinates, zero-based within one timecode day."""
import re

TC = re.compile(r'([0-9]{2}):([0-9]{2}):([0-9]{2})([:;])([0-9]{2})')

def frame_number(label: str, base: int, drop: bool) -> int:
    match = TC.fullmatch(label)
    if not match:
        raise ValueError(f'无法识别时码 {label!r}')
    hh, mm, ss, ff = map(int, match.group(1, 2, 3, 5))
    if hh >= 24 or mm >= 60 or ss >= 60 or ff >= base:
        raise ValueError(f'时码超出单日或帧号范围 {label}')
    if match[4] == ';' and not drop:
        raise ValueError(f'分号时码与 NDF 计数冲突 {label}')
    minute = hh * 60 + mm
    skipped = 0
    if drop:
        if base not in (30, 60):
            raise ValueError('DF 只适用于 30000/1001 或 60000/1001')
        per_minute = base // 15
        if mm % 10 and ss == 0 and ff < per_minute:
            raise ValueError(f'DF 跳过这个编号 {label}')
        skipped = per_minute * (minute - minute // 10)
    return (minute * 60 + ss) * base + ff - skipped
