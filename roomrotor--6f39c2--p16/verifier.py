"""Check local Irving proof rules against original preferences, without invoking the solver."""
from problem import InputError, audit, partner_map


def require(ok, message):
    if not ok:
        raise InputError(message)


def verify(prefs, cert):
    require(isinstance(cert, dict) and cert.get("schema") == "roomrotor/1", "证书格式不正确")
    status = cert.get("status")
    require(status in ("stable", "impossible"), "证书结果无效")
    terminal = "pairs" if status == "stable" else "empty"
    require(set(cert) == {"schema", "status", "steps", terminal}, "证书字段不完整或多余")
    require(isinstance(cert["steps"], list), "steps 须为数组")
    active = {p: set(row) for p, row in prefs.items()}
    outgoing = {}
    rotated = False

    def row(p):
        return [q for q in prefs[p] if q in active[p]]

    def unlink(p, q):
        active[p].remove(q)
        active[q].remove(p)

    for index, step in enumerate(cert["steps"], 1):
        def check(ok, detail):
            require(ok, f"第 {index} 步无效，{detail}")

        check(isinstance(step, dict), "应为事件对象")
        check(all(active.values()), "已出现空表")
        if step.get("kind") == "proposal":
            check(set(step) == {"kind", "from", "to", "rejected"}, "求婚事件字段不符")
            a, b = step["from"], step["to"]
            check(isinstance(a, str) and a in prefs and a not in outgoing, "提议者必须空闲")
            check(not rotated and row(a)[0] == b, "须向当前首选提议，且处于第一阶段")
            receiver = row(b)
            cutoff = receiver.index(a)
            losers = receiver[cutoff + 1:]
            check(step["rejected"] == losers, "被拒名单与收件人排序不符")
            for loser in losers:
                if outgoing.get(loser) == b:
                    del outgoing[loser]
                unlink(b, loser)
            outgoing[a] = b
        elif step.get("kind") == "rotation":
            check(set(step) == {"kind", "cycle", "removed"}, "旋转事件字段不符")
            check(len(outgoing) == len(prefs), "第一阶段尚未结束")
            rotated = True
            cycle = step["cycle"]
            check(isinstance(cycle, list) and len(cycle) >= 2, "旋转至少需要两人")
            check(all(isinstance(p, str) and p in prefs for p in cycle)
                  and len(set(cycle)) == len(cycle), "旋转成员须已知且唯一")
            expected = set()
            for i, p in enumerate(cycle):
                choices = row(p)
                check(len(choices) >= 2, "旋转成员须有次选")
                q = choices[1]
                next_p = cycle[(i + 1) % len(cycle)]
                ranking = row(q)
                check(ranking[-1] == next_p and row(next_p)[0] == q,
                      "次选的末选须为下一位，且下一位首选须回指")
                # Recover the strictly worse active neighbors from original ranks.
                for z in prefs[q][prefs[q].index(p) + 1:]:
                    if z in active[q]:
                        expected.add(tuple(sorted((q, z))))
            check(step["removed"] == [list(e) for e in sorted(expected)], "旋转删边集合不符")
            for p, q in expected:
                unlink(p, q)
        else:
            check(False, "未知事件")

    if status == "impossible":
        empty = sorted(p for p in prefs if not active[p])
        require(empty and cert["empty"] == empty, "无解必须以真实且完整的空表名单结束")
    else:
        mate = partner_map(prefs, cert["pairs"])
        require(len(outgoing) == len(prefs) and all(active[p] == {mate[p]} for p in prefs),
                "最终配对须由已完成的单元素表给出")
        require(audit(prefs, cert["pairs"])["stable"], "原始偏好中存在阻塞对")
    return {"verified": True, "status": status, "steps_checked": len(cert["steps"])}
