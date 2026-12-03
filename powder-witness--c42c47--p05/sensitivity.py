"""Compare peak evidence under two controlled instrument assumptions."""
from report import save_csv


def indexed(result, obs):
    """Each compatible edge keeps both sides of single-phase competition."""
    models = {}
    rows = [{} for _ in obs]
    for phase, (lines, assigned, compatible) in result.items():
        owners = {j:i+1 for i,j in assigned.items()}
        for j,line in enumerate(lines):
            key = (phase, line.label)
            models[key] = line.angle
        for i, candidates in enumerate(compatible):
            for j in candidates:
                line = lines[j]
                rows[i][phase, line.label] = (
                    "assigned" if assigned.get(i) == j else "alternative",
                    owners.get(j, ""),  # observation using this model line, if any
                    lines[assigned[i]].label if i in assigned else "")
    return models, rows


def state(edges):
    return ("unassigned","unique","ambiguous")[min(2,len({phase for phase,_ in edges}))]


def compare(obs, before, after, name, base_cfg, new_cfg):
    models_a, a = indexed(before, obs)
    models_b, b = indexed(after, obs)
    overview, details = [], []
    absent = ("none","","")
    for i, (angle, _) in enumerate(obs):
        row_a, row_b = a[i], b[i]
        changed = row_a != row_b
        overview.append(dict(scenario=name,observed_id=i+1,two_theta=angle,
                             base_state=state(row_a),test_state=state(row_b),
                             evidence="changed" if changed else "stable",
                             base_assigned="; ".join(f"{p} {h}" for (p,h),e in row_a.items() if e[0]=="assigned"),
                             test_assigned="; ".join(f"{p} {h}" for (p,h),e in row_b.items() if e[0]=="assigned")))
        for key in sorted(row_a.keys() | row_b.keys()):
            entry = dict(scenario=name,observed_id=i+1,two_theta=angle,phase=key[0],hkl=key[1])
            for prefix,models,edges,cfg in (("base",models_a,row_a,base_cfg),("test",models_b,row_b,new_cfg)):
                predicted = models.get(key)
                role,owner,own_hkl = edges.get(key,absent)
                entry.update({
                    f"{prefix}_tol":cfg["tolerance"], f"{prefix}_offset":cfg["offset"],
                    f"{prefix}_state":state(edges), f"{prefix}_role":role,
                    f"{prefix}_model":round(predicted,6) if predicted is not None else "",
                    f"{prefix}_delta":round(angle-predicted,6) if predicted is not None else "",
                    f"{prefix}_model_owner_id":owner, f"{prefix}_obs_assigned_hkl":own_hkl})
            if row_a.get(key,absent)==row_b.get(key,absent):
                entry["change"]="stable"
            elif key not in row_a:
                entry["change"]="gained"
            elif key not in row_b:
                entry["change"]="lost"
            else:
                entry["change"]="reassigned"
            details.append(entry)
    return overview, details


def markdown_cell(value):
    return str(value).replace("|", "&#124;").replace("\n"," ").replace("\r"," ")


def export(out, obs, base_cfg, before, scenarios):
    overview, details = [], []
    md = ["# 逐峰复测清单", "",
          f'基准采用 ±{base_cfg["tolerance"]:g}° 容差和 {base_cfg["offset"]:+g}° 理论零偏。'
          "每个场景只改变一个仪器参数。下表列出兼容、分配或竞争对象发生变化的观测。",""]
    for cfg, result, name in scenarios:
        summary, pairs = compare(obs, before, result, name, base_cfg, cfg)
        overview.extend(summary)
        details.extend(pairs)
        changed = [r for r in summary if r["evidence"]=="changed"]
        md += [f"## {name}", "",
               f'容差 ±{cfg["tolerance"]:g}°，理论零偏 {cfg["offset"]:+g}°。'
               f'{len(changed)} / {len(obs)} 条观测的配对证据变化。',""]
        if changed:
            md += ["| 峰号 · 实测 2θ | 位置兼容 | 基准分配 | 场景分配 |",
                   "|---|---|---|---|"]
            for r in changed:
                md.append(f'| #{r["observed_id"]} · {r["two_theta"]:.3f}° | {r["base_state"]} → {r["test_state"]} '
                          f'| {markdown_cell(r["base_assigned"]) or "—"} | {markdown_cell(r["test_assigned"]) or "—"} |')
            md.append("")
    md += ["[全部观测的稳定性](sensitivity-peaks.csv) · [各晶面族的残差与争用对象](sensitivity-pairs.csv)", "",
           "stable 指在列出的对照条件下配对关系相同。残差仍可能随零偏改变。"
           "新增匹配只证明对应位置进入窗口，判相还需结合该相未见的强反射。"]
    (out/"sensitivity.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    save_csv(out/"sensitivity-peaks.csv",list(overview[0]),overview)
    fields = ["scenario","observed_id","two_theta","phase","hkl"] + [
        f"{prefix}_{k}" for prefix in ("base","test") for k in (
            "tol","offset","state","role","model","delta","model_owner_id","obs_assigned_hkl")] + ["change"]
    save_csv(out/"sensitivity-pairs.csv",fields,details)
