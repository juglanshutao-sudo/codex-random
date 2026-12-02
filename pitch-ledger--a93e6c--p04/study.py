"""Run from this directory with python study.py run --out out."""
import argparse
import csv
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import platform
import wave

import numpy as np

from estimators import estimate, FRAME, METHODS, PRIMARY
from signals import cases, central, DEFAULT_SEED, load_wav, RATE, save_wav, synthesize, TYPES

COUNTS = ("correct", "octave_up", "octave_down", "other_pitch", "miss", "false_alarm", "correct_unvoiced")


def classify(reference, hz):
    if reference is None:
        return ("false_alarm" if hz is not None else "correct_unvoiced"), None
    if hz is None:
        return "miss", None
    cents = 1200 * math.log2(hz / reference)
    for center, label in [(0, "correct"), (1200, "octave_up"), (-1200, "octave_down")]:
        # Allow binary64 log/exp round-off at the inclusive cent limit.
        if abs(cents - center) <= 50 + 1e-10:
            return label, cents
    return "other_pitch", cents


def rounded(x):
    return None if x is None else round(x, 8)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows):
    sums = []
    for kind in (*TYPES, "noise", "silence", "ALL"):
        for method in METHODS:
            selected = [r for r in rows if r["method"] == method and (kind == "ALL" or r["kind"] == kind)]
            n = len(selected)
            counts = Counter(row["outcome"] for row in selected)
            voiced = sum(r["reference_hz"] is not None for r in selected)
            unvoiced = n - voiced
            sums.append(dict(kind=kind, method=method, n=n, voiced=voiced, unvoiced=unvoiced,
                             **{k: counts[k] for k in COUNTS},
                             accuracy_50=rounded(counts["correct"] / voiced) if voiced else None,
                             false_alarm_rate=rounded(counts["false_alarm"] / unvoiced) if unvoiced else None))
    return sums


def contrasts(rows):
    clean = [r for r in rows if r["kind"] in ("harmonic", "missing_f0") and r["method"] in PRIMARY]
    correct = {m: {r["case"] for r in clean if r["method"] == m and r["outcome"] == "correct"} for m in PRIMARY}
    total = len(clean) // len(PRIMARY)
    miss = {}
    for kind in ("snr0", "snr20"):
        group = [r for r in rows if r["kind"] == kind and r["method"] == "yin"]
        miss[kind] = {"miss": sum(r["outcome"] == "miss" for r in group), "n": len(group)}
    return {
        "H1": {
            "yin_correct": len(correct["yin"]), "acf_correct": len(correct["acf"]), "n_pairs": total,
            "only_yin": len(correct["yin"] - correct["acf"]), "only_acf": len(correct["acf"] - correct["yin"]),
            "both_correct": len(correct["acf"] & correct["yin"]),
            "neither_correct": total - len(correct["acf"] | correct["yin"]),
            "supported": len(correct["yin"]) > len(correct["acf"]),
        },
        "H2": {**miss, "supported": miss["snr0"]["miss"] / miss["snr0"]["n"] >
               miss["snr20"]["miss"] / miss["snr20"]["n"]},
    }


def report(path, seed, rows, summaries, hypotheses):
    h1, h2 = hypotheses["H1"], hypotheses["H2"]
    early_primary = sum(r["outcome"] == "correct" for r in rows
                        if r["method"] == "acf_early" and r["kind"] in ("harmonic", "missing_f0"))
    weak_up = sum(r["outcome"] == "octave_up" for r in rows
                  if r["method"] == "acf_early" and r["kind"] == "weak_odd")
    lines = [
        "# Pitch Ledger 实验读数", "",
        f"种子 {seed}，{len(rows)//len(METHODS)} 个一秒片段。每种方法每段仅测中央 64 ms 一次。", "",
        f"- H1 {'在声明范围内获得支持' if h1['supported'] else '假设被反驳'}。普通乐音与缺失基音共 "
        f"{h1['n_pairs']} 对，YIN 正确 {h1['yin_correct']}，ACF 正确 {h1['acf_correct']}。"
        f"仅 YIN 正确 {h1['only_yin']} 对，仅 ACF 正确 {h1['only_acf']} 对。",
        f"- H2 {'在声明范围内获得支持' if h2['supported'] else '假设被反驳'}。YIN 在 0 dB 拒答 "
        f"{h2['snr0']['miss']}/{h2['snr0']['n']}，20 dB 拒答 {h2['snr20']['miss']}/{h2['snr20']['n']}。",
        f"- 选峰敏感性（次分析）。保留相同相关曲线、频率范围和 0.65 门限，改选距最强峰 ≤0.02 的最短延迟，"
        f"普通音与缺基音的正确计数为 {early_primary}/{h1['n_pairs']}，弱奇谐波高八度 {weak_up}/15。"
        "主组排名随周期优先级改变。",
        "", "## 各条件的原始计数", "",
        "|条件|方法|有音高|无音高|±50 音分内|高八度|低八度|其他音高错|漏检|误报|正确拒答|",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summaries:
        fields = ("kind", "method", "voiced", "unvoiced", *COUNTS)
        lines.append("|" + "|".join(str(row[k]) for k in fields) + "|")
    lines += ["", "## 同一段 WAV 的三个读数", "",
              "固定展示第三个音高（196 Hz）、第一组相位，并展示固定噪声及静音。"
              "第三列方法 acf_early 是次分析，选取与最强峰相关系数相差 ≤0.02 的最早局部峰。点击编号下载音频。", "",
              "|WAV|参考 Hz|YIN Hz|ACF Hz|ACF 短延迟 Hz|", "|---|---:|---:|---:|---:|"]
    examples = [r for r in rows if r["method"] == "yin" and r["wav"]]
    lookup = {(r["case"],r["method"]):r for r in rows}
    for y in examples:
        a = lookup[(y["case"],"acf")]
        early = lookup[(y["case"],"acf_early")]
        hz = lambda value: "—" if value is None else f"{value:.2f}"
        lines.append(f"|[{y['case']}]({y['wav']})|{hz(y['reference_hz'])}|"
                     f"{hz(y['estimate_hz'])}|{hz(a['estimate_hz'])}|{hz(early['estimate_hz'])}|")
    lines += ["", "所有输入案例均可按 ID 重建；逐例明细记录拒答前候选延迟、强度和音频指纹。"
              "统计仅适用于指定的规则、音色、频段与条件。[逐例 CSV](cases.csv) · [分层 CSV](summary.csv) · "
              "[假设及配对计数](hypotheses.json)", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def run(out, seed):
    out.mkdir(parents=True, exist_ok=True)
    (out / "wav").mkdir(exist_ok=True)
    rows = []
    for case in cases():
        pcm, achieved = synthesize(case, seed)
        digest = hashlib.sha256(pcm.tobytes()).hexdigest()
        example = (case.pitch_index == 2 or case.reference is None) and case.rep == 0
        wav = f"wav/{case.id}.wav" if example else ""
        if example:
            save_wav(out / wav, pcm)
            pcm = load_wav(out / wav)
            if hashlib.sha256(pcm.tobytes()).hexdigest() != digest:
                raise ValueError("WAV round trip changed measured samples")
        for method, reading in estimate(central(pcm, FRAME), RATE).items():
            outcome, cents = classify(case.reference, reading.hz)
            rows.append(dict(case=case.id, kind=case.kind, seed=seed, replicate=case.rep + 1,
                             nominal_hz=case.nominal, reference_hz=case.reference, snr_db=case.snr,
                             achieved_pre_fade_snr_db=rounded(achieved), method=method,
                             estimate_hz=rounded(reading.hz), candidate_lag_samples=rounded(reading.lag),
                             strength=rounded(reading.strength), decision=reading.decision,
                             signed_cents=rounded(cents), outcome=outcome, pcm_sha256=digest, wav=wav))
    summary = summarize(rows)
    hypotheses = contrasts(rows)
    write_csv(out / "cases.csv", rows)
    write_csv(out / "summary.csv", summary)
    (out / "hypotheses.json").write_text(json.dumps(hypotheses, indent=2) + "\n")
    env = {"seed": seed, "python": platform.python_version(), "numpy": np.__version__,
           "rate_hz": RATE, "center_frame_samples": FRAME, "rng": "PCG64", "study_version": 3}
    (out / "environment.json").write_text(json.dumps(env, indent=2) + "\n")
    report(out / "report.md", seed, rows, summary, hypotheses)
    print(f"{len(rows)} readings · {len(rows)//len(METHODS)} clips · {out/'report.md'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    batch = commands.add_parser("run", help="regenerate CSVs, report and ten representative WAVs")
    batch.add_argument("--out", type=Path, default=Path("out"))
    export = commands.add_parser("export", help="regenerate a mono PCM WAV from its case ID")
    export.add_argument("case")
    export.add_argument("wav", type=Path)
    for command in (batch, export):
        command.add_argument("--seed", type=int, default=DEFAULT_SEED)
    inspect = commands.add_parser("measure", help="estimate the central 64 ms of a 16 kHz mono PCM WAV")
    inspect.add_argument("wav", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "run":
            run(args.out, args.seed)
        elif args.command == "export":
            match = next((c for c in cases() if c.id == args.case), None)
            if not match:
                parser.error("unknown case ID; see cases.csv")
            pcm, _ = synthesize(match, args.seed)
            save_wav(args.wav, pcm)
            print(args.wav)
        else:
            for method, reading in estimate(central(load_wav(args.wav), FRAME), RATE).items():
                hz = "unvoiced" if reading.hz is None else f"{reading.hz:.6f} Hz"
                print(f"{method:3s}  {hz:16s}  {reading.decision}")
    except (OSError, EOFError, ValueError, wave.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
