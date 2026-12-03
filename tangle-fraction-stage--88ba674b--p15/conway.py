"""Exact arithmetic for the two classroom tangle commands."""
from math import gcd
import re


def reduced(p, q):
    if p == q == 0:
        raise ValueError("0/0 不是射影分数")
    if q == 0:
        return (1, 0)
    g = gcd(p, q) * (1 if q > 0 else -1)
    return (p // g, q // g)


def fraction(text):
    text = text.strip().replace("−", "-")
    if text.lower() in {"inf", "+inf", "-inf", "∞", "+∞", "-∞"}:
        return (1, 0)
    if not re.fullmatch(r"[+-]?[0-9]+(?:/[+-]?[0-9]+)?", text):
        raise ValueError("分数请写成整数、p/q 或 inf（无穷）")
    p, _, q = text.partition("/")
    return reduced(int(p), int(q or 1))


def show(value):
    p, q = value
    return "∞" if q == 0 else f"{p}/{q}"


def move(value, command):
    p, q = value
    if command == "ROTATE":
        return reduced(-q, p)
    if command == "SWAP":
        return reduced(p + q, q)
    raise ValueError(f"未知口令 {command}")


def words(source):
    if source.strip().lower() in {"", "empty"}:
        return []
    found = []
    for token in source.upper().split():
        if token in {"SWAP", "ROTATE"}:
            found.append(token)
        elif re.fullmatch("[SR]+", token):
            found.extend("SWAP" if c == "S" else "ROTATE" for c in token)
        else:
            raise ValueError(f"未知口令 {token}，请使用 SWAP、ROTATE 或 S/R 字母串")
    if len(found) > 1024:
        raise ValueError("一次演算最多 1024 步")
    return found


def untangle(value, limit=1024):
    """Generate forward commands using only the current projective fraction."""
    result = []
    while value != (0, 1):
        p, q = value
        if p < 0:
            count = (-p + q - 1) // q
            command = "SWAP"
        else:
            count, command = 1, "ROTATE"
        if len(result) + count > limit:
            raise ValueError(f"解缠超过 {limit} 步，超出本次口令卡容量")
        result.extend([command] * count)
        value = reduced(p + count * q, q) if p < 0 else move(value, command)
    return result


def representative(value, limit=1024):
    """Expand the signed simple continued fraction into a drawing recipe."""
    p, q = value
    if q == 0:
        return ["ROTATE"]
    sign = 1 if p >= 0 else -1
    p = abs(p)
    digits = []
    while q:
        a, rest = divmod(p, q)
        digits.append(a)
        p, q = q, rest
    commands = []
    for i in reversed(range(len(digits))):
        if i < len(digits) - 1:
            commands.append("ROTATE")
        if len(commands) + digits[i] > limit:
            raise ValueError(f"标准图构造超过 {limit} 步，超出绘图容量")
        twist = sign * (-1) ** i
        commands.extend(["SWAP" if twist == 1 else "BACKSWAP"] * digits[i])
    return commands
