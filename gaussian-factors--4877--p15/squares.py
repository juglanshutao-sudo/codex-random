"""Enumerate all unordered nonnegative coordinates of a given Gaussian norm."""
from factor import MAX_NORM, multiply, rational_factors, split_prime


def powers(base, exponent):
    values = [(1, 0)]
    for _ in range(exponent):
        values.append(multiply(values[-1], base))
    return values


def representations(n):
    if not 0 <= n <= MAX_NORM:
        raise ValueError(f"平方和查询要求 0 ≤ n ≤ {MAX_NORM}。")
    if n == 0:
        return {"n": n, "rational": [], "obstruction": None, "pairs": [[0, 0]], "signed_count": 1}
    rational = rational_factors(n)
    info = [{"p": p, "exponent": e} for p, e in rational.items()]
    for p, e in rational.items():
        if p % 4 == 3 and e % 2:
            return {"n": n, "rational": info, "obstruction": p, "pairs": [], "signed_count": 0}

    points = [(1, 0)]
    for p, e in rational.items():
        if p == 2:
            choices = [powers((1, 1), e)[-1]]
        elif p % 4 == 3:
            choices = [(p**(e//2), 0)]
        else:
            prime, _ = split_prime(p)
            direct = powers(prime, e)
            conjugate = [(a, -b) for a, b in direct]
            choices = [multiply(direct[k], conjugate[e-k]) for k in range(e+1)]
        points = [multiply(z, w) for z in points for w in choices]
    # Multiplying by units and taking conjugates implement all sign changes and swaps.
    ordered = sorted({(min(abs(a),abs(b)), max(abs(a),abs(b))) for a,b in points})
    return {"n": n, "rational": info, "obstruction": None,
            "pairs": [list(pair) for pair in ordered], "signed_count": 4*len(points)}


def display_squares(result):
    n = result["n"]
    terms = [f"{r['p']}^{r['exponent']}" if r['exponent'] > 1 else str(r["p"])
             for r in result["rational"]]
    if terms:
        print(f"有理分解    {n} = {' × '.join(terms)}")
    if result["obstruction"] is not None:
        p = result["obstruction"]
        print(f"无解    {p} ≡ 3 (mod 4) 的指数为奇数。该素数出现在高斯范数中时，指数必为偶数。")
        return
    for row in result["rational"]:
        if row["p"] % 4 == 1:
            print(f"  分裂素数 {row['p']} 的指数 {row['exponent']} "
                  f"可在共轭因子间分配 {row['exponent']+1} 种。")
    print("平方和    0 ≤ x ≤ y")
    for x, y in result["pairs"]:
        print(f"  {n} = {x}² + {y}²")
    print(f"无序非负表示 {len(result['pairs'])} 组    算入顺序与正负号共 {result['signed_count']} 个格点")
