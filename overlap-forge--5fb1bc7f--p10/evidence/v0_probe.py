"""Small experimental oracle. Find redex intersections in concrete binary words."""
from itertools import product

def peak(rules):
    for n in range(1, 2 * max(len(a) for a, b in rules)):
        for letters in product("ab", repeat=n):
            w = "".join(letters)
            arms = [(i, k, w[:k] + b + w[k+len(a):])
                    for i, (a, b) in enumerate(rules)
                    for k in range(n-len(a)+1) if w.startswith(a,k)]
            for j, (i,k,u) in enumerate(arms):
                for h,l,v in arms[j+1:]:
                    a, c = rules[i][0], rules[h][0]
                    if min(k,l) or max(k+len(a), l+len(c)) != n or max(k,l) >= min(k+len(a),l+len(c)):
                        continue
                    u0, v0 = reduce(u,rules), reduce(v,rules)
                    if u0 != v0:
                        return w, i+1, h+1, sorted((u0,v0),key=lambda s:(len(s),s),reverse=True)

def reduce(w,rules):
    while True:
        for a,b in rules:
            if a in w:
                w=w.replace(a,b,1)
                break
        else:
            return w

if __name__ == "__main__":
    rules=[("aa",""),("aaa","ab")]
    print("initial", rules)
    while result := peak(rules):
        print("peak, rules (1-based), new equation", result)
        rules.append(tuple(result[-1]))
        assert len(rules) < 10
    print("residual nonjoining peaks: 0")
