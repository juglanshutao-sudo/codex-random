"""Reproduce the registered headwind adaptation study with the standard library."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from adapt import Adapter, episode_start
from slope import CONDITIONS, LIMIT, STARTS, Learner, rollout, summary, write_csv

ROOT = Path(__file__).resolve().parent


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checkpoint(out, method, seed, budget):
    return out / "checkpoints" / f"{method}.{seed}.{budget}.json"


def evaluate(policy, method, seed, budget, protocol, out):
    rows = []
    for trial, start in enumerate(protocol["starts"]):
        rule = method == "rule"
        trace = rollout(policy, start, protocol["condition"], "momentum" if rule else "learned")
        stop = trace[-1]["stop"]
        if stop not in ("goal", "limit") or (stop == "limit" and len(trace) != LIMIT):
            raise ValueError("评估轨迹终止记录异常")
        key = dict(method=method, seed=seed, budget=budget, condition=protocol["condition"],
                   trial=trial, start=start)
        rows.append(dict(**key, stop=stop, goal=(stop == "goal"), steps=len(trace),
                         max_x=max(start, max(r["next_x"] for r in trace))))
        export_policy = (method in ("warm", "cold") and seed == protocol["trace_seed"]
                         and budget in (0, protocol["budgets"][-1]))
        if trial == protocol["trace_index"] and (rule or export_policy):
            # A hand-coded rule has no action values.
            if rule:
                for r in trace:
                    r.update(left="", coast="", right="")
            name = "rule" if rule else f"{method}.{seed}.{budget}"
            write_csv(out / "traces" / f"{name}.csv", trace)
    return rows


def compare(a, b):
    if a["goal"] != b["goal"]:
        return "win" if a["goal"] else "loss"
    if not a["goal"] or a["steps"] == b["steps"]:
        return "tie"
    return "win" if a["steps"] < b["steps"] else "loss"


def paired_results(groups, protocol):
    pairs, counts = [], []
    for seed in protocol["seeds"]:
        for budget in protocol["budgets"]:
            warm = groups["warm", seed, budget]
            for method, other_seed, other_budget in (("cold", seed, budget), ("zero-shot", seed, 0),
                                                    ("rule", "", 0)):
                other = groups[method, other_seed, other_budget]
                header = dict(method_a="warm", method_b=method, seed=seed, budget=budget,
                              other_seed=other_seed, other_budget=other_budget)
                tally = dict(win=0, tie=0, loss=0)
                for trial, (start, a, b) in enumerate(zip(protocol["starts"], warm, other, strict=True)):
                    if (a["trial"], a["start"]) != (trial, start) or (b["trial"], b["start"]) != (trial, start):
                        raise ValueError("评估试车缺少对应的预注册起点")
                    outcome = compare(a, b)
                    tally[outcome] += 1
                    pairs.append(dict(**header, trial=trial, start=start, stop_a=a["stop"],
                                      steps_a=a["steps"], stop_b=b["stop"], steps_b=b["steps"],
                                      outcome=outcome))
                counts.append(dict(**header, n=len(warm), wins=tally["win"], ties=tally["tie"],
                                   losses=tally["loss"]))
    return pairs, counts


def audit_start(audit, eval_starts, env, method, seed, episode, start, used_steps):
    if start in eval_starts:
        raise ValueError(f"训练起点与评估重叠: {env}, {method}, {seed}, {episode}, {start}")
    audit.append(dict(condition=env, method=method, seed=seed, episode=episode,
                      start=start, used_steps=used_steps, matches_eval=False))


def audit_target(adapter, seed, method, eval_starts, audit):
    history = adapter.learner.history
    if (len(history) != adapter.episode or
            sum(r["steps"] for r in history) + adapter.episode_steps != adapter.steps):
        raise ValueError("回合记录与实际目标交互数不符")
    # Include the initialized current episode, even if its first action is still pending.
    starts = [(r["start"], r["steps"]) for r in history] + [(adapter.start_x, adapter.episode_steps)]
    for episode, (start, used) in enumerate(starts):
        if start != episode_start(seed, episode):
            raise ValueError("已记录的目标训练起点与预定种子不符")
        audit_start(audit, eval_starts, "headwind", method, seed, episode, start, used)


def prove_resume(out, method, seed, protocol):
    split = protocol["resume_step"]
    base = Adapter.load(checkpoint(out, method, seed, 0))
    base.advance(split)
    path = out / "resume" / f"{method}.{seed}.{split}.json"
    base.save(path)
    reopened = Adapter.load(path)
    if reopened.steps != split or reopened.episode != 0 or reopened.episode_steps != split:
        raise ValueError("指定断点没有落在首个训练回合的预定位置")
    records = []
    with tempfile.TemporaryDirectory() as temp:
        replay_file = Path(temp) / "replayed.json"
        for budget in protocol["budgets"]:
            if budget <= split:
                continue
            reopened.advance(budget - reopened.steps)
            reopened.save(replay_file)
            original = checkpoint(out, method, seed, budget)
            equal = original.read_bytes() == replay_file.read_bytes()
            if not equal:
                raise ValueError(f"断点重开未逐字节复现: {method}, {seed}, {budget}")
            records.append(dict(method=method, seed=seed, resume_step=split, split_sha256=sha256(path),
                                budget=budget, continuous_sha256=sha256(original),
                                reopened_sha256=sha256(replay_file), byte_equal=equal))
    return records


def build(out, protocol):
    for name in ("checkpoints", "traces", "resume"):
        (out / name).mkdir()
    eval_starts = set(protocol["starts"])
    if (len(eval_starts) != len(protocol["starts"]) or eval_starts.intersection(STARTS)
            or protocol["limit"] != LIMIT
            or tuple(CONDITIONS[protocol["condition"]]) != (protocol["gravity"], protocol["drag"])):
        raise ValueError("起点或物理条件不符合冻结协议")
    groups, costs, resumed, audit = {}, [], [], []

    def record(method, seed, budget, policy, source_steps=0, source_episodes=0,
               target_episodes=0, steps_in_episode=0):
        rows = evaluate(policy, method, seed, budget, protocol, out)
        groups[method, seed, budget] = rows
        costs.append(dict(method=method, seed=seed, budget=budget, source_steps=source_steps,
                          source_episodes=source_episodes, target_steps=budget,
                          completed_target_episodes=target_episodes, steps_in_episode=steps_in_episode,
                          total_training_steps=source_steps + budget,
                          evaluation_steps=sum(r["steps"] for r in rows)))

    record("rule", "", 0, Learner())
    for seed in protocol["seeds"]:
        spec = protocol["source"][str(seed)]
        path = ROOT / spec["file"]
        if sha256(path) != spec["sha256"]:
            raise ValueError(f"源档校验失败: {path}")
        source = Learner.load(path)
        source_steps = sum(r["steps"] for r in source.history)
        if (source.seed, len(source.history), source_steps) != (seed, spec["episodes"], spec["transitions"]):
            raise ValueError("源档训练记录与冻结清单不符")
        for episode, r in enumerate(source.history):
            audit_start(audit, eval_starts, "standard", "source", seed, episode, r["start"], r["steps"])
        record("zero-shot", seed, 0, source, source_steps, len(source.history))
        for method in ("warm", "cold"):
            adapter = Adapter.start(seed, method, path.parent)
            expected = source.weights if method == "warm" else {}
            if adapter.steps != 0 or adapter.learner.weights != expected:
                raise ValueError("初始权重或目标成本不符合协议")
            for budget in protocol["budgets"]:
                adapter.advance(budget - adapter.steps)
                if adapter.steps != budget:
                    raise ValueError("目标训练实际交互数与预算不符")
                saved = checkpoint(out, method, seed, budget)
                adapter.save(saved)
                # Evaluation reads an independent checkpoint, leaving the training trajectory intact.
                frozen = Adapter.load(saved)
                record(method, seed, budget, frozen.learner,
                       source_steps if method == "warm" else 0,
                       len(source.history) if method == "warm" else 0,
                       frozen.episode, frozen.episode_steps)
            audit_target(adapter, seed, method, eval_starts, audit)
            resumed.extend(prove_resume(out, method, seed, protocol))

    pairs, counts = paired_results(groups, protocol)
    write_csv(out / "trials.csv", [r for rows in groups.values() for r in rows])
    write_csv(out / "summary.csv", [dict(method=m, seed=s, budget=b, **summary(rows))
                                    for (m, s, b), rows in groups.items()])
    write_csv(out / "pair-trials.csv", pairs)
    write_csv(out / "paired.csv", counts)
    write_csv(out / "costs.csv", costs)
    write_csv(out / "resume.csv", resumed)
    write_csv(out / "start-audit.csv", audit)


def run(out):
    protocol = json.loads((ROOT / "r1/protocol.json").read_text(encoding="utf-8"))
    out = out.resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"请指定新目录或空目录: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".r1-build-", dir=out.parent) as temp:
        staging = Path(temp) / "results"
        staging.mkdir()
        build(staging, protocol)
        staging.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        run(args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
