#!/usr/bin/env python3
"""Inspect, teach and evaluate an offline hyphenation model."""
import argparse
import json
import sys
from pathlib import Path
from composition import proof
from hyphen_model import (DATA, DEFAULT_MODEL, decode, evaluate, features, guess, marked_word,
                          normalized, persist, restore, trained)


def main():
    p = argparse.ArgumentParser(description="断词工坊 · Hyphen Lab")
    sub = p.add_subparsers(dest="cmd", required=True)
    train = sub.add_parser("train", help="从训练分区学习，保存新模型")
    train.add_argument("--output", type=Path, required=True)
    train.add_argument("--labels", type=Path, help="叠加本社词表，UTF-8 每行一个标注词")
    lookup = sub.add_parser("lookup", help="查 TUGboat 出版例外与源文件行号")
    lookup.add_argument("word")
    pred = sub.add_parser("predict", help="预测并解释一个或多个单词")
    pred.add_argument("words", nargs="+")
    pred.add_argument("--explain", action="store_true")
    fix = sub.add_parser("correct", help="录入本社标注并重新训练")
    fix.add_argument("marked", nargs="+")
    fix.add_argument("--output", type=Path, required=True)
    ev = sub.add_parser("evaluate", help="按未见词测试，输出 JSON")
    wrap = sub.add_parser("fit", help="按本行余栏计算可排入的片段")
    wrap.add_argument("word")
    wrap.add_argument("columns", type=int)
    wrap.add_argument("--left-min", type=int, default=2)
    wrap.add_argument("--right-min", type=int, default=3)
    wrap.add_argument("--engine", choices=("agree","model"), default="agree")
    for cmd in (pred, fix, ev, wrap):
        cmd.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    args = p.parse_args()
    if args.cmd == "lookup":
        key = normalized(args.word)
        for line_no, raw in enumerate(DATA.read_text(encoding="ascii").splitlines(), 1):
            for token in raw.partition("%")[0].split():
                if token.replace("-", "").lower() == key:
                    print(f"{token}   data/ushyphex.tex:{line_no}   [TUGboat 出版例外]")
                    return
        print(f"{args.word}   [TUGboat 例外表未收录]")
        return
    if args.cmd == "train":
        labels = {}
        if args.labels:
            for line_no, line in enumerate(args.labels.read_text(encoding="utf8").splitlines(), 1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                try:
                    word, _ = decode(line)
                    if word in labels and labels[word] != line.lower():
                        raise ValueError("同一词在文件内有冲突标注")
                    labels[word] = line.lower()
                except ValueError as err:
                    raise ValueError(f"{args.labels} 第 {line_no} 行 · {err}") from err
        model = trained(labels)
        persist(args.output, model)
        print(f"已保存 {model['training_words']} 个训练词学习的模型 · {args.output}")
        return
    model = restore(args.model)
    if args.cmd == "predict":
        keys = [normalized(word) for word in args.words]
        for word, key in zip(args.words, keys):
            cuts = guess(model, key)
            personal = key in model["corrections"]
            print(f"{marked_word(word, cuts)}   [{'人工勘误' if personal else '模型候选'}]")
            if args.explain:
                for i in range(1, len(key)):
                    votes = [(f, model['weights'].get(f, 0.0)) for f in features(key, i)]
                    strongest = sorted(votes, key=lambda pair: -abs(pair[1]))[:3]
                    terms = "  ".join(f"{f} {v:+.2f}" for f,v in strongest)
                    print(f"  {i:>3} {word[:i]}|{word[i:]}  {'开' if i in cuts else '合'} "
                          f"模型分 {sum(v for _, v in votes):+.3f}  {terms}")
    elif args.cmd == "fit":
        result = proof(model, args.word, args.columns, args.left_min, args.right_min, args.engine)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.cmd == "correct":
        batch = {}
        for label in args.marked:
            w, _ = decode(label)
            if w in batch and batch[w] != label.lower():
                raise ValueError(f"同一批次对 {w} 有冲突勘误")
            batch[w] = label.lower()
        corrections = {**model["corrections"], **batch}
        result = trained(corrections)
        persist(args.output, result)
        print(f"已重训并保存 · {len(corrections)} 条人工勘误 · {args.output}")
    else:
        print(json.dumps(evaluate(model), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as err:
        sys.exit(f"错误 · {err}")
