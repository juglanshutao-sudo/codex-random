"""Strict, complete, even-sized one-pool input contract."""
def validate(profile):
    if not isinstance(profile, dict) or len(profile) < 2 or len(profile) % 2:
        raise ValueError("偏好须为对象且人数为大于零的偶数")
    names = set(profile)
    if any(not isinstance(p, str) or not p.strip() or not p.isprintable() for p in names):
        raise ValueError("成员名须为非空可打印字符串")
    for p, row in profile.items():
        if (not isinstance(row, list) or len(row) != len(names) - 1
                or any(not isinstance(q, str) for q in row) or set(row) != names - {p}):
            raise ValueError(f"{p} 的一行须把其他所有人各列一次，顺序表示严格偏好")
    return {p: list(profile[p]) for p in sorted(profile)}
