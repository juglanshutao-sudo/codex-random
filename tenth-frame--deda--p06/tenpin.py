"""Tenpin scratch score, with a stable address for each frame."""
from dataclasses import dataclass


class LedgerError(ValueError):
    pass


@dataclass(frozen=True)
class Rack:
    standing: int
    fresh: bool


def next_rack(number, balls):
    if not balls:
        return Rack(10, True)
    if len(balls) == 1:
        if balls[0] == 10:
            return Rack(10, True) if number == 10 else None
        return Rack(10 - balls[0], False)
    if number == 10 and len(balls) == 2:
        a, b = balls
        if a == 10:
            return Rack(10, True) if b == 10 else Rack(10 - b, False)
        if a + b == 10:
            return Rack(10, True)
    return None


def pinfall(token, rack):
    if token == "X":
        if rack.fresh:
            return 10
        raise LedgerError("X 只用于新架，清空旧架请输入 /")
    if token == "/":
        if not rack.fresh:
            return rack.standing
        raise LedgerError("/ 只用于清空上一球留下的瓶")
    if token == "-":
        return 0
    if token not in {str(n) for n in range(11)}:
        raise LedgerError(f"无法识别投球 {token!r}，请输入 0–10、X、/ 或 -")
    pins = int(token)
    if pins > rack.standing:
        raise LedgerError(f"本架仅余 {rack.standing} 瓶，不能击倒 {pins} 瓶")
    return pins


def mark(pins, rack):
    if pins == rack.standing:
        return "X" if rack.fresh else "/"
    return str(pins) if pins else "-"


def tokens(words):
    for word in words:
        if not word:
            raise LedgerError("投球不能为空")
        word = word.upper()
        yield from ([word] if word == "10" else word)


def parse_frame(number, words):
    balls = []
    for token in tokens(words):
        rack = next_rack(number, balls)
        if rack is None:
            raise LedgerError(f"第 {number} 格已封格，多出 {token!r}")
        balls.append(pinfall(token, rack))
    if not balls:
        raise LedgerError("至少需要一球")
    return balls


def add(frames, words):
    frames = [list(frame) for frame in frames]
    for token in tokens(words):
        if not frames or next_rack(len(frames), frames[-1]) is None:
            if len(frames) == 10:
                raise LedgerError("第十格已结束，不能再投")
            frames.append([])
        number = len(frames)
        balls = frames[-1]
        try:
            balls.append(pinfall(token, next_rack(number, balls)))
        except LedgerError as exc:
            raise LedgerError(f"第 {number} 格第 {len(balls) + 1} 球：{exc}") from exc
    return frames


def notation(number, balls):
    return "".join(mark(p, next_rack(number, balls[:i])) for i, p in enumerate(balls))


def rows(frames):
    deliveries = [(f, b, p) for f, balls in enumerate(frames, 1)
                  for b, p in enumerate(balls, 1)]
    offset = total = 0
    for number, balls in enumerate(frames, 1):
        offset += len(balls)
        rack = next_rack(number, balls)
        need = 0
        if number < 10 and rack is None:
            need = 2 if balls == [10] else int(sum(balls) == 10)
        bonus = deliveries[offset:offset + need]
        missing = need - len(bonus)
        score = None
        if rack is not None:
            status = "待投第%d球" % (len(balls) + 1)
        elif missing:
            status = f"待 {missing} 球红利"
        else:
            score = sum(balls) + sum(p for _, _, p in bonus)
            total += score
            status = "结清"
        yield (number, notation(number, balls), score, total if score is not None else None,
               status, " ".join(f"{f}.{b}={p}" for f, b, p in bonus))


def replacement(frames, number, words):
    if not 1 <= number <= len(frames):
        raise LedgerError("只能更正已有格")
    balls = parse_frame(number, words)
    if number < len(frames) and next_rack(number, balls) is not None:
        raise LedgerError("后续格已有记录，请输入本格的全部球")
    if frames[number - 1] == balls:
        raise LedgerError("倒瓶与原记录相同")
    return frames[:number - 1] + [balls] + frames[number:]
