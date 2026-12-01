"""Render the reasons for a verified forced-edge decision using original ranks."""
from audit import verify


def explain(profile, report):
    verify(profile, report)
    outcome = report["decision"]
    a, b = outcome["pair"]
    lines = [f"固定左侧 {a} 与右侧 {b}。双方分别将对方排在第 "
             f"{profile.lrank[a][b]+1}、{profile.rrank[b][a]+1} 位。"]
    if outcome["status"] == "supported":
        lines.append("存在稳定完整分配。以下各行给出双方对现伴侣的名次。")
        for p, q in sorted(outcome["matching"].items()):
            lines.append(f"{p} → {q}（左第 {profile.lrank[p][q]+1}，右第 {profile.rrank[q][p]+1}）")
        return lines

    lines.append("固定后无法稳定地配齐。逐个解释耗尽选择的左侧成员。")
    history = {}
    held = {}
    for step, (proposer, receiver, dismissed) in enumerate(outcome["proposals"], 1):
        if proposer != dismissed:
            held[receiver] = proposer
        if dismissed is not None:
            history[dismissed, receiver] = step, held[receiver]
    for p in outcome["unmatched_left"]:
        lines.append(f"左侧 {p} 的原始志愿依次如下。")
        for q in profile.left[p]:
            if q == b:
                reason = f"已经为 {a} 保留"
            elif (p, q) in history:
                step, other = history[p, q]
                reason = (f"在第 {step} 次提议被拒，{q} 当时保留 {other}"
                          f"（第 {profile.rrank[q][other]+1} 位，{p} 为第 {profile.rrank[q][p]+1} 位）")
            else:
                causes = []
                if p in outcome["must_beat_right"] and profile.lrank[p][b] < profile.lrank[p][q]:
                    causes.append(f"{p} 与 {b} 会形成阻挡对")
                if q in outcome["must_beat_left"] and profile.rrank[q][a] < profile.rrank[q][p]:
                    causes.append(f"{a} 与 {q} 会形成阻挡对")
                if not causes:
                    raise ValueError("verified transcript omitted an exhausted choice")
                reason = "；".join(causes)
            lines.append(f"  第 {profile.lrank[p][q]+1} 位 {q}：{reason}。")
    return lines
