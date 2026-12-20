#!/usr/bin/env python3
"""Audit a complete Posting Run R1 benchmark and summarize its paired observations."""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from math import ceil, isclose
import os
from pathlib import Path
import re
from statistics import median
import tempfile

from bench import schedules

HERE = Path(__file__).resolve().parent
CODECS = ("gap", "fill", "raw")
CACHES = ("hot", "cold")
ROUNDS = 15
SEED = 13021313


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load_json(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        check(reader.fieldnames and len(reader.fieldnames) == len(set(reader.fieldnames)),
              f"{path.name}: missing or duplicate column names")
        for row in reader:
            check(None not in row and None not in row.values(), f"{path.name}: malformed row {reader.line_num}")
            yield row


def read_inputs(run, inputs, answer_path):
    env = load_json(run / "environment.json")
    manifest = load_json(inputs / "manifest.json")
    for path in [inputs / name for name in ("docs.jsonl", "queries.json", "vocabulary.json")] + [answer_path]:
        actual = digest(path)
        check(actual == env["input_sha256"].get(path.name), f"input digest mismatch: {path.name}")
        if path != answer_path:
            check(actual == manifest["files"][path.name]["sha256"], f"freeze digest mismatch: {path.name}")
    for path in (HERE / "bench.py", HERE.parent / "posting.py"):
        check(digest(path) == env["implementation_sha256"].get(path.name),
              f"implementation digest mismatch: {path.name}")
    queries = load_json(inputs / "queries.json")
    vocab = load_json(inputs / "vocabulary.json")
    answers = load_json(answer_path)
    ids = [q["id"] for q in queries]
    nf = Counter(q["family"] for q in queries)
    check(len(set(ids)) == 16 and nf == {"term": 8, "and": 8} and set(ids) == set(answers), "invalid queries")
    check(env["rounds"] == ROUNDS and env["seed"] == SEED and env["queries"] == 16 and
          env["codecs"] == list(CODECS) and env["width_docids"] == 1024, "unexpected benchmark design")
    check(env["documents"] == env["universe"] == manifest["counts"]["documents"] and
          env["vocabulary_size"] == len(vocab) == manifest["counts"]["vocabulary"], "unexpected corpus size")
    check(type(env["page_bytes"]) is int and env["page_bytes"] > 0, "invalid page size")
    check(vocab == sorted(set(vocab)), "invalid frozen vocabulary")
    for q in queries:
        terms, answer = q["terms"], answers[q["id"]]
        check(len(terms) == len(set(terms)) == (1 if q["family"] == "term" else 2) and
              all(t in vocab for t in terms), f"invalid terms: {q['id']}")
        check(isinstance(answer, list) and all(type(i) is int and 0 <= i < env["universe"] for i in answer)
              and answer == sorted(set(answer)), f"invalid oracle answer: {q['id']}")
    return env, queries, vocab, answers


def load_files(run, vocab, env):
    options = [run / name for name in ("files.csv", "files.csv.gz") if (run / name).exists()]
    check(len(options) == 1, "provide exactly one files.csv or files.csv.gz")
    size = env["universe"]
    header = 16 + 4 * (ceil(size / 1024) + 1)
    files, frequencies = {}, {}
    has_indexes = (run / "indexes").is_dir()
    for row in read_csv(options[0]):
        pos, term, codec = int(row["term_position"]), row["term"], row["codec"]
        key = codec, term
        df, payload, base, total = (int(row[k]) for k in ("df", "payload_bytes", "directory_header_bytes", "file_bytes"))
        check(0 <= pos < len(vocab) and term == vocab[pos] and codec in CODECS and key not in files,
              f"wrong or duplicate term file: {key}")
        check(0 < df <= size and frequencies.setdefault(term, df) == df, f"document frequency mismatch: {key}")
        check(payload > 0 and base == header and total == payload + header and
              (codec != "raw" or payload == ceil(size / 8)), f"bad serialized size: {key}")
        check(row["relative_path"] == f"indexes/{codec}/{pos:06d}.pr01" and
              re.fullmatch(r"[0-9a-f]{64}", row["sha256"]), f"bad file location or digest: {key}")
        if has_indexes:
            path = run / row["relative_path"]
            check(path.stat().st_size == total and digest(path) == row["sha256"], f"index bytes differ: {key}")
        files[key] = (total, base, df)
    check(len(files) == len(vocab) * 3, "incomplete file inventory")
    return files, has_indexes


def cache_sample(row, lengths, page_size):
    state = row["cache"]
    actual = json.loads(row["resident_per_file_json"])
    pages = json.loads(row["pages_per_file_json"])
    target = [ceil(size / page_size) for size in lengths]
    check(isinstance(pages, list) and all(type(p) is int for p in pages) and pages == target and
          isinstance(actual, list) and len(actual) == len(target) and
          all(r is None or (type(r) is int and 0 <= r <= p) for r, p in zip(actual, target)),
          "per-file cache evidence contradicts file sizes")
    check(int(row["total_pages"]) == sum(target) and row["resident_pages"] ==
          ("" if None in actual else str(sum(actual))), "incorrect resident-page totals")
    check(int(row["advice_calls"]) == (len(lengths) if state == "cold" else 0), "incorrect cache advice count")
    check(None not in actual or row["cache_error"], "missing mincore reading without recorded error")
    expected = all(r == (p if state == "hot" else 0) for r, p in zip(actual, target)) and not row["cache_error"]
    check(row["cache_verified"] == str(int(expected)), "cache verification disagrees with resident pages or error")
    observed = int(row["observed_elapsed_ns"])
    check(observed > 0 and row["elapsed_ns"] == (str(observed) if expected else ""), "invalid elapsed time or eligibility")
    return observed if expected else None


def collect(rows, queries, env, files, answers):
    by_id = {q["id"]: q for q in queries}
    ordering = {(r, q["id"], *pair): (qpos, cpos)
                for r, qpos, q, sequence in schedules(queries, ROUNDS, SEED)
                for cpos, pair in enumerate(sequence, 1)}
    cells = defaultdict(dict)
    availability = Counter()
    for row in rows:
        r, qid, codec, cache = int(row["round"]), row["query_id"], row["codec"], row["cache"]
        key = qid, codec, cache
        schedule_key = r, *key
        check(schedule_key in ordering and r not in cells[key], f"unexpected or duplicate sample: {schedule_key}")
        check((int(row["query_position"]), int(row["condition_position"])) == ordering[schedule_key],
              f"order inconsistent with seed: {schedule_key}")
        q = by_id[qid]
        terms = q["terms"]
        operands = [files[codec, t] for t in terms]
        lengths = [f[0] for f in operands]
        base = sum(f[1] for f in operands)
        check(row["family"] == q["family"] and json.loads(row["terms_json"]) == terms, f"query text mismatch: {key}")
        check(int(row["files"]) == len(terms) and int(row["file_bytes"]) == sum(lengths)
              and int(row["directory_header_bytes"]) == base, f"operand size mismatch: {key}")
        # Every decoder reads the full posting list(s) for these two query families.
        check(int(row["logical_payload_bytes"]) == sum(lengths) - base, f"full-list logical byte mismatch: {key}")
        check(row["exact_ordered_match"] == "1" and int(row["hits"]) == len(answers[qid])
              and (len(terms) != 1 or operands[0][2] == len(answers[qid])), f"oracle mismatch: {key}")
        check(int(row["minor_faults"]) >= 0 and int(row["major_faults"]) >= 0, "invalid fault counters")
        latency = cache_sample(row, lengths, env["page_bytes"])
        cells[key][r] = latency
        availability[codec, cache] += int(latency is not None)
    check(sum(map(len, cells.values())) == len(ordering) == 1440, "incomplete 15-round observation matrix")
    return cells, availability


def validate_summary(summary, available):
    check(summary["observations"] == summary["exact_ordered_matches"] == 1440, "summary count mismatch")
    seen = set()
    for item in summary["availability"]:
        key = item["codec"], item["cache"]
        check(key in set(product(CODECS, CACHES)) and key not in seen, "invalid summary availability key")
        seen.add(key)
        check(item["attempted"] == 240 and item["verified"] == available[key]
              and isclose(item["fraction"], available[key] / 240, rel_tol=1e-12, abs_tol=1e-12),
              f"summary availability mismatch: {key}")
    check(len(seen) == 6, "missing summary availability")


def paired(gap, fill):
    ratios = [Fraction(fill[r], gap[r]) for r in gap if fill[r] is not None and gap[r] is not None]
    n = len(ratios)
    low = sum(x < 1 for x in ratios)
    high = sum(x > 1 for x in ratios)
    middle = median(ratios) if n else None
    verdict = "unresolved"
    if n >= 12 and low * 5 >= n * 4 and middle <= Fraction(9, 10):
        verdict = "fill"
    if n >= 12 and high * 5 >= n * 4 and middle >= Fraction(11, 10):
        verdict = "gap"
    return {"paired": n, "fill_faster_votes": low, "gap_faster_votes": high, "ties": n-low-high,
            "median_fill_over_gap": "" if middle is None else round(float(middle), 8),
            "latency_direction": verdict}


def smaller(gap, fill):
    return "gap" if gap < fill else "fill" if fill < gap else "tie"


def relation(resource_winner, latency_winner):
    if latency_winner == "unresolved" or resource_winner == "tie":
        return "unresolved" if latency_winner == "unresolved" else "resource tie"
    return "same" if resource_winner == latency_winner else "opposite"


def tables(queries, answers, files, cells, env):
    measurements, comparisons = [], []
    for q in queries:
        qid = q["id"]
        common = {"query": qid, "family": q["family"], "terms": " AND ".join(q["terms"]), "hits": len(answers[qid])}
        for cache in CACHES:
            details = {}
            for codec in CODECS:
                operand = [files[codec, t] for t in q["terms"]]
                total = sum(f[0] for f in operand)
                base = sum(f[1] for f in operand)
                valid = sorted(v for v in cells[qid, codec, cache].values() if v is not None)
                detail = dict(codec=codec, cache=cache, verified=len(valid), excluded=ROUNDS-len(valid),
                              operand_bytes=total, header_directory_bytes=base, logical_payload_bytes=total-base,
                              docid_pages=len(operand)*ceil(env["universe"]/1024),
                              file_pages=sum(ceil(f[0]/env["page_bytes"]) for f in operand),
                              p50_ns=median(valid) if valid else "",
                              p95_ns=valid[ceil(len(valid)*.95)-1] if valid else "")
                measurements.append(dict(**common, **detail))
                details[codec] = detail
            pair = paired(cells[qid,"gap",cache], cells[qid,"fill",cache])
            space = smaller(details["gap"]["operand_bytes"], details["fill"]["operand_bytes"])
            logic = smaller(details["gap"]["logical_payload_bytes"], details["fill"]["logical_payload_bytes"])
            comparisons.append(dict(**common, cache=cache, **pair, smaller_operands=space,
                                    fewer_logical_bytes=logic,
                                    latency_vs_space=relation(space, pair["latency_direction"]),
                                    latency_vs_logical=relation(logic, pair["latency_direction"])))
    return measurements, comparisons


def md_report(query_cells, pairs, totals, env, availability, binaries_checked):
    lines = ["# CLDR 法语检索实测汇总", "",
             f"固定 {env['documents']} 个文档、{env['vocabulary_size']} 个词和 16 个查询，15 轮共 1440 次。"
             f"逐次有序答案匹配记录均通过，计时样本通过页驻留核验的有 {sum(availability.values())} 次。", "",
             f"机器为 {env['cpu_model']}，文件系统为 {env['filesystem_mount']}，操作系统页长为 {env['page_bytes']} 字节。"
             "热态要求全部操作数文件页驻留，冷态要求全部不驻留。错误或页状态不满足的样本从时延和配对中排除。", "",
             "## 全词表空间", "",
             "|格式|词文件数|封装总字节|头与目录字节|负载字节|",
             "|---|---:|---:|---:|---:|"]
    for codec, total, header in totals:
        lines.append(f"|{codec}|{env['vocabulary_size']}|{total}|{header}|{total-header}|")
    lines += ["", ("已逐文件核对在场索引与清单 SHA-256。" if binaries_checked else
                   "本归档以文件清单记载的长度和摘要为依据。复跑索引二进制文件时可逐项核对其 SHA-256。"),
              "", "## 逐查询、逐格式时延", "",
              "下表数字为已核验样本的 p50 / p95（微秒）。p50 取中位数，p95 取 nearest-rank"
              "（排序后的第 ceil(0.95n) 项，15 个样本时等于最大值）。破折号表示没有符合条件的样本。"
              "raw 为直接位图对照，采用相同 PR01 封装和查询路径。", "",
              "|查询|实际词|命中|缓存|gap µs|fill µs|raw µs|符合条件数 gap / fill / raw|",
              "|---|---|---:|---|---:|---:|---:|---|"]
    cells = {(r["query"], r["cache"], r["codec"]): r for r in query_cells}
    def latency(row):
        return "—" if row["p50_ns"] == "" else f"{row['p50_ns']/1000:.3f} / {row['p95_ns']/1000:.3f}"
    for p in pairs:
        group = [cells[p["query"], p["cache"], codec] for codec in CODECS]
        columns = [p["query"], p["terms"], str(p["hits"]), p["cache"]]
        columns.extend(latency(row) for row in group)
        columns.append(" / ".join(str(row["verified"]) for row in group))
        lines.append("|" + "|".join(columns) + "|")
    lines += ["", "## 同轮比较", "",
              "比值为 fill/gap。严格更快的票数只在同一轮、同一查询且两边均核验的样本上计算。"
              "至少 12 对、至少 80% 严格同向，且逐对比值的中位数 ≤0.9 或 ≥1.1，才记录该方向。"
              "未达门槛记为 unresolved。same / opposite 分别表示更省字节的格式与更快格式同向 / 反向。"
              "单次全表查询中两种压缩格式的目录长度相同，体积方向与逻辑读量方向恰好一致。", "",
              "|查询|缓存|配对|fill 快 / gap 快 / 平|比值中位|描述性方向|空间更小|逻辑量更小|耗时对空间 / 逻辑|",
              "|---|---|---:|---|---:|---|---|---|---|"]
    for p in pairs:
        ratio = p["median_fill_over_gap"]
        cols = [p["query"],p["cache"],str(p["paired"]),
                " / ".join(str(p[k]) for k in ("fill_faster_votes","gap_faster_votes","ties")),
                "—" if ratio == "" else f"{ratio:.4f}",p["latency_direction"],p["smaller_operands"],
                p["fewer_logical_bytes"],f"{p['latency_vs_space']} / {p['latency_vs_logical']}"]
        lines.append("|" + "|".join(cols) + "|")
    lines += ["", "## 原始位图对照与查询工作量", "",
              "每格列出操作数完整文件字节 / 实际解码逻辑负载字节。两词 AND 合计两份文件，"
              "重复轮次和冷热复用相同索引。文件系统页与文档号页、每组排除数、纳秒级结果详见 CSV。", "",
              "|查询|gap 字节|fill 字节|raw 字节|", "|---|---:|---:|---:|"]
    for p in pairs:
        if p["cache"] == "hot":
            rs = [cells[p["query"],"hot",codec] for codec in CODECS]
            lines.append("|" + "|".join([p["query"], *(f"{r['operand_bytes']} / {r['logical_payload_bytes']}" for r in rs)]) + "|")
    lines += ["", "[全量查询统计](query-cells.csv) · [配对方向及票数](paired.csv)", ""]
    return "\n".join(lines)


def csv_text(rows):
    import io
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def write_files(out, artifacts):
    out.mkdir(parents=True, exist_ok=True)
    # All validation and rendering finish before the first destination is touched.
    with tempfile.TemporaryDirectory(dir=out) as temp:
        for name, body in artifacts.items():
            (Path(temp) / name).write_text(body, encoding="utf-8")
        for name in artifacts:
            os.replace(Path(temp) / name, out / name)


def analyze(run, out, inputs, answers_path):
    env, queries, vocab, answers = read_inputs(run, inputs, answers_path)
    files, binaries_checked = load_files(run, vocab, env)
    cells, availability = collect(read_csv(run / "observations.csv"), queries, env, files, answers)
    validate_summary(load_json(run / "summary.json"), availability)
    query_cells, pairs = tables(queries, answers, files, cells, env)
    totals = [(c, sum(files[c,t][0] for t in vocab), sum(files[c,t][1] for t in vocab)) for c in CODECS]
    report = md_report(query_cells, pairs, totals, env, availability, binaries_checked)
    write_files(out, {"query-cells.csv": csv_text(query_cells), "paired.csv": csv_text(pairs), "report.md": report})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, default=HERE / "inputs")
    parser.add_argument("--answers", type=Path, default=HERE / "evidence" / "answers.json")
    args = parser.parse_args()
    try:
        analyze(args.run, args.out, args.inputs, args.answers)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as e:
        parser.exit(2, f"analyze: {e}\n")
    print(f"Validated 1440 observations; wrote query-cells.csv, paired.csv and report.md to {args.out}")


if __name__ == "__main__":
    main()
