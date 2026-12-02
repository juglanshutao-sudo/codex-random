"""Small permutation quotients provide one-sided proofs when free words expand."""
from random import Random

SCHEMA = "artin-permutation-witness-v1"
DEGREE = 7


def conjugate(a, b):
    """Return a b a^-1 as a permutation table, with functions composed on the left."""
    result = [0] * len(a)
    for k, value in enumerate(a):
        result[value] = a[b[k]]
    return tuple(result)


def invert(p):
    result = [0] * len(p)
    for k, value in enumerate(p):
        result[value] = k
    return tuple(result)


def act(assignment, word):
    result = list(map(tuple, assignment))
    for letter in word:
        i = abs(letter)-1
        a, b = result[i:i+2]
        if letter > 0:
            result[i:i+2] = conjugate(a, b), a
        else:
            result[i:i+2] = b, conjugate(invert(b), a)
    return result


def find_witness(n, left, right):
    for seed in (59, 163, 997, 2903):
        rng = Random(seed)
        initial = [rng.sample(range(DEGREE), DEGREE) for _ in range(n)]
        a, b = act(initial, left), act(initial, right)
        for i, (u, v) in enumerate(zip(a, b)):
            if u != v:
                return dict(schema=SCHEMA, strands=n, left=left, right=right, generator=i+1,
                            assignment=initial, left_values=[list(p) for p in a],
                            right_values=[list(p) for p in b])
    return None


def verify(doc):
    fields = {"schema", "strands", "left", "right", "generator", "assignment", "left_values", "right_values"}
    if type(doc) is not dict or set(doc) != fields or doc["schema"] != SCHEMA:
        raise ValueError("置换证书字段不符")
    n, g = doc["strands"], doc["generator"]
    if type(n) is not int or not 2 <= n <= 256 or type(g) is not int or not 1 <= g <= n:
        raise ValueError("置换证书股数或生成元越界")
    alphabet = set(range(DEGREE))
    for key in ("assignment", "left_values", "right_values"):
        values = doc[key]
        if type(values) is not list or len(values) != n:
            raise ValueError(f"置换证书 {key} 缺少生成元")
        for p in values:
            if (type(p) is not list or len(p) != DEGREE or any(type(j) is not int for j in p)
                    or set(p) != alphabet):
                raise ValueError("置换须为 0 至 6 的一个全排列")
    if doc["left_values"][g-1] == doc["right_values"][g-1]:
        raise ValueError("选定生成元在两个置换表中相同")
    initial = list(map(tuple, doc["assignment"]))
    for side in ("left", "right"):
        word = doc[side]
        if type(word) is not list or any(type(i) is not int or not 1 <= abs(i) < n for i in word):
            raise ValueError(f"置换证书 {side} 含非法交叉")
        # Reverse the certificate one crossing at a time by direct point lookup.
        # This checker does not use the forward simulator or its conjugation formula.
        rows = list(map(tuple, doc[side + "_values"]))
        for crossing in reversed(word):
            i = abs(crossing) - 1
            a, b = rows[i:i+2]
            if crossing > 0:
                undo_b = invert(b)
                rows[i:i+2] = b, tuple(undo_b[a[b[x]]] for x in range(DEGREE))
            else:
                undo_a = invert(a)
                rows[i:i+2] = tuple(a[b[undo_a[x]]] for x in range(DEGREE)), a
        if rows != initial:
            raise ValueError(f"置换证书 {side} 反向重放未返回初始赋值")
