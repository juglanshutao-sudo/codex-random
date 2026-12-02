#!/usr/bin/env python3
"""Word Pair Atelier · offline word alignment and review."""
import argparse
import json
import sqlite3
import sys

from aligner import alignment, digest, links, read_pairs, symmetrize, tokens, train
from storage import load_model, review_key, revisions, revise, save_model


def edges_text(edges):
    return " ".join(f"{i}-{j}" for i, j in edges)


def show_json(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False))


def show_alignment(result):
    for name, key in [("源", "source"), ("目标", "target")]:
        print(f"{name}   " + "   ".join(f"{i} {w}" for i, w in enumerate(result[key])))
    print("交集   " + (edges_text(result["intersection"]) or "∅"))
    print("单向   " + (edges_text(result["disagreement"]) or "∅"))
    if result["method"] != "intersection":
        for stage, extra in result["additions"].items():
            print(f"{stage} 新增   " + (edges_text(extra) or "∅"))
    for label, key, candidates in [("目标 ← 源", "forward", result["source"]),
                                   ("源 ← 目标", "reverse", result["target"])]:
        print(f"\n{label}    词 / 状态 / 概率最高的三个位置")
        for row in result[key]:
            probs = row["posterior"]
            ordered = sorted(range(len(probs)), key=lambda i: -probs[i])
            entries = []
            for i in ordered[:3]:
                name = f"{i-1}:{candidates[i-1]}" if i else "NULL"
                entries.append(f"{name} {probs[i]:.3f}")
            print(f"  {row['index']} {row['word']}  [{row['status']}]  " + "  ".join(entries))
    if result["history"]:
        print("\n修订记录")
        for entry in result["history"]:
            print(f"  v{entry['version']}  {entry['utc']} UTC  {entry['note']}  "
                  f"{edges_text(entry['edges']) or '∅'}")
    print(f"\n采用 v{result['version']}   " + (edges_text(result["effective"]) or "∅"))


def metrics(counts):
    tp, predicted, gold = counts
    return {"correct": tp, "predicted": predicted, "gold": gold,
            "precision": tp / predicted if predicted else None,
            "recall": tp / gold if gold else None,
            "f1": 2 * tp / (predicted + gold) if predicted + gold else None}


def score(model, heldout, compare=False):
    train_ids = set(model["train_pair_ids"])
    systems = ["intersection", "forward_links", "reverse_links", "diagonal_baseline"]
    methods = ["grow-diag-final", "union"] if compare else []
    systems.extend(methods)
    totals = {name: [0, 0, 0] for name in systems}
    rows = []
    for lineno, (src, tgt, gold) in enumerate(heldout, 1):
        if digest([src, tgt]) in train_ids:
            raise ValueError(f"留出集第 {lineno} 行和训练句对重合")
        result = alignment(model, src, tgt)
        result["diagonal_baseline"] = {(i, i) for i in range(min(len(src), len(tgt)))}
        comparison = {}
        for method in methods:
            chosen, additions = symmetrize(result["forward_links"], result["reverse_links"], method)
            result[method] = chosen
            extra = set(chosen) - set(result["intersection"])
            comparison[method] = {"added_correct": sorted(extra & gold), "added_wrong": sorted(extra - gold),
                                  "stages": additions}
        for name in systems:
            proposed = set(result[name])
            counts = [len(proposed & gold), len(proposed), len(gold)]
            totals[name] = [a + b for a, b in zip(totals[name], counts)]
        chosen = set(result["intersection"])
        rows.append({"line": lineno, "source": src, "target": tgt,
                     "intersection": sorted(chosen), "missing": sorted(gold - chosen),
                     "extra": sorted(chosen - gold)})
        if compare:
            rows[-1]["comparison"] = comparison
    return {"sentence_count": len(rows), "scores": {k: metrics(v) for k,v in totals.items()},
            "details": rows}


def main():
    parser = argparse.ArgumentParser(description="离线 IBM Model 1 双向词对齐与修订")
    cmds = parser.add_subparsers(dest="command", required=True)
    fit = cmds.add_parser("train", help="只读双列 TSV，输出新模型")
    fit.add_argument("corpus")
    fit.add_argument("model")
    fit.add_argument("--iterations", type=int, default=12)
    align = cmds.add_parser("align", help="显示逐词后验或导出对齐")
    edit = cmds.add_parser("revise", help="提交完整替换词边，保留历史")
    for cmd in (align, edit):
        cmd.add_argument("model")
        cmd.add_argument("source", help="引号包围的源句")
        cmd.add_argument("target", help="引号包围的目标句")
        cmd.add_argument("--reviews", required=cmd is edit, help="SQLite 修订库路径")
    align.add_argument("--sym", choices=["intersection", "grow-diag-final", "union"],
                       default="intersection", help="自动候选生成方法；已保存修订优先采用")
    align.add_argument("--format", choices=["text", "json", "pharaoh"], default="text")
    edit.add_argument("--edges", required=True, help="完整的 i-j 词边，用空文本表示清空")
    edit.add_argument("--base", default=0, type=int, help="读取时的修订版本")
    edit.add_argument("--note", required=True)
    evaluate = cmds.add_parser("score", help="以三列金标 TSV 评分")
    evaluate.add_argument("model")
    evaluate.add_argument("heldout")
    evaluate.add_argument("--compare", action="store_true", help="增加两种扩边方法及逐句增边得失")
    evaluate.add_argument("--check-train", metavar="TSV", help="另读训练 TSV 核对句数和全部去重指纹")
    lex = cmds.add_parser("lexicon", help="查询某词的训练词汇概率")
    lex.add_argument("model")
    lex.add_argument("word", help="查 NULL 时传入空字符串")
    lex.add_argument("--direction", choices=["forward", "reverse"], default="forward")
    args = parser.parse_args()
    if args.command == "train":
        model = train(read_pairs(args.corpus), args.iterations)
        save_model(args.model, model)
        show_json({"model": args.model, "sentence_count": model["sentence_count"],
                   "model_id": digest(model), "iterations": model["iterations"],
                   "log_likelihood": model["log_likelihood"]})
        return
    model = load_model(args.model)
    if args.command == "score":
        if args.check_train:
            pairs = read_pairs(args.check_train)
            ids = {digest([s, t]) for s, t in pairs}
            if len(pairs) != model["sentence_count"] or ids != set(model["train_pair_ids"]):
                raise ValueError("给定训练语料与模型记载的句数或指纹集合不符")
        show_json(score(model, read_pairs(args.heldout, gold=True), compare=args.compare))
        return
    if args.command == "lexicon":
        word = tokens(args.word) if args.word else [""]
        if len(word) != 1 or word[0] not in model[args.direction]:
            raise ValueError("请输入当前方向词表中的单个词")
        row = model[args.direction][word[0]]
        show_json({"word": word[0] or None, "direction": args.direction,
                   "translations": sorted(row.items(), key=lambda x: (-x[1], x[0]))})
        return
    source, target = tokens(args.source), tokens(args.target)
    result = alignment(model, source, target)
    model_id = digest(model)
    key = review_key(model_id, result)
    if args.command == "revise":
        chosen = links(args.edges, source, target)
        version = revise(args.reviews, key, args.base, chosen, args.note)
        print(f"已保存修订 v{version}   {edges_text(sorted(chosen)) or '∅'}")
        return
    history = revisions(args.reviews, key) if args.reviews else []
    suggested, additions = symmetrize(result["forward_links"], result["reverse_links"], args.sym)
    result.update(method=args.sym, suggested=suggested, additions=additions)
    result.update(model_id=model_id, history=history, version=history[-1]["version"] if history else 0,
                  effective=history[-1]["edges"] if history else suggested)
    if args.format == "json":
        show_json(result)
    elif args.format == "pharaoh":
        print(edges_text(result["effective"]))
    else:
        show_alignment(result)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error) as exc:
        sys.exit(f"错误：{exc}")
