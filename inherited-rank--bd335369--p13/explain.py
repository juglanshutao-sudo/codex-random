"""Account for every observed CPU tick of one named lock request in both replays."""


def holder_path(frame, job):
    path = []
    seen = set()
    while job in frame["wait"] and job not in seen:
        seen.add(job)
        lock = frame["wait"][job]
        owner = frame["owner"][lock]
        path.append((job, lock, owner))
        job = owner
    return tuple(path)


def account(trace, job, lock, occurrence):
    seen = 0
    for index, frame in enumerate(trace["frames"]):
        requests = frame["event"] in ("lock", "block") or frame.get("reason") == "recursive-lock"
        if requests and frame.get("job") == job and frame.get("lock") == lock:
            seen += 1
            if seen == occurrence:
                break
    else:
        return dict(outcome="unreached", terminal=trace["status"], at=trace["time"])

    start = frame["t"]
    if frame["event"] != "block":
        outcome = "immediate" if frame["event"] == "lock" else "recursive-lock"
        return dict(outcome=outcome, at=start)

    segments = []
    totals = dict(holder=0, other=0)
    end = None
    for f in trace["frames"][index + 1:]:
        if f["event"] == "unlock" and f["lock"] == lock and f["handoff"] == job:
            end = f["t"]
            break
        if f["event"] != "cpu":
            continue
        path = holder_path(f, job)
        cpu = f["job"]
        group = "holder" if cpu in {owner for _, _, owner in path} else "other"
        step = dict(cpu=cpu, group=group, path=path, priority=f["effective"][cpu])
        totals[group] += f["end"] - f["t"]
        if segments and segments[-1]["step"] == step and segments[-1]["end"] == f["t"]:
            segments[-1]["end"] = f["end"]
        else:
            segments.append(dict(start=f["t"], end=f["end"], step=step))
    cutoff = trace["time"] if end is None else end
    if sum(totals.values()) != cutoff - start:
        raise ValueError("observed wait is not completely accounted for by CPU ticks")
    return dict(outcome="open" if end is None else "handoff", start=start, end=end,
                cutoff=cutoff, terminal=trace["status"], segments=segments, totals=totals)


def explain_request(record, job, lock, occurrence):
    spec = next((j for j in record["script"]["jobs"] if j["id"] == job), None)
    if spec is None:
        raise ValueError(f"unknown job {job}")
    count = spec["script"].count(["lock", lock])
    if occurrence < 1 or occurrence > count:
        raise ValueError(f"{job} has {count} lock request(s) for {lock}; requested {occurrence}")
    print(f"{job} 申请 {lock}，脚本内第 {occurrence} 次")
    durations = {}
    for mode in ("off", "on"):
        a = account(record[mode], job, lock, occurrence)
        print(f"PI {mode}")
        if a["outcome"] == "unreached":
            print(f"  未执行至此申请；记录在 t={a['at']} 以 {a['terminal']} 停止")
            continue
        if a["outcome"] == "recursive-lock":
            print(f"  t={a['at']} 递归申请已持有的锁，运行停止")
            continue
        if a["outcome"] == "immediate":
            durations[mode] = 0
            print(f"  t={a['at']} 立即取得，等待 0 拍")
            continue
        cutoff = a["cutoff"]
        duration = cutoff - a["start"]
        if a["end"] is None:
            print(f"  t={a['start']} 开始等待，至 t={cutoff} ({a['terminal']}) 仍未取得；"
                  f"已观察 {duration} 拍")
        else:
            durations[mode] = duration
            print(f"  等待 [{a['start']},{cutoff})，共 {duration} 拍，末端交接")
        for seg in a["segments"]:
            step = seg["step"]
            chain = job + "".join(f" -{name}-> {holder}" for _, name, holder in step["path"])
            role = "持锁链" if step["group"] == "holder" else "链外"
            print(f"  [{seg['start']},{seg['end']}) {chain} | CPU {step['cpu']} "
                  f"(实际优先级 {step['priority']}，{role})")
        print(f"  持锁链执行 {a['totals']['holder']} 拍，链外执行 {a['totals']['other']} 拍")
    if len(durations) == 2:
        print(f"等待拍数差（关闭 − 开启）= {durations['off'] - durations['on']}")
