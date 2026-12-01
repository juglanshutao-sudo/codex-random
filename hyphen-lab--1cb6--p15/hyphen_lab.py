#!/usr/bin/env python3
"""Inspect, teach and evaluate an offline hyphenation model."""
import argparse
import json
import sys
from pathlib import Path
from hyphen_model import (DEFAULT_MODEL, decode, evaluate, features, guess, marked_word,
                          normalized, persist, restore, trained)


def main():
    p = argparse.ArgumentParser(description="折行校对台 · Hyphen Lab")
    sub = p.add_subparsers(dest="cmd", required=True)
    train = sub.add_parser("train", help="从训练分区学习，保存新模型")
    train.add_argument("--output", type=Path, required=True)
    pred = sub.add_parser("predict", help="预测并解释一个或多个单词")
    pred.add_argument("words", nargs="+")
    pred.add_argument("--explain", action="store_true")
    fix = sub.add_parser("correct", help="录入本社标注并重新训练")
    fix.add_argument("marked", nargs="+")
    fix.add_argument("--output", type=Path, required=True)
    ev = sub.add_parser("evaluate", help="按未见词测试，输出 JSON")
    for cmd in (pred, fix, ev):
        cmd.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    args = p.parse_args()
    if args.cmd == "train":
        model = trained()
        persist(args.output, model)
        print(f"已保存 {model['training_words']} 个训练词学习的模型 · {args.output}")
        return
    model = restore(args.model)
    if args.cmd == "predict":
        for word in args.words:
            key = normalized(word)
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
    elif args.cmd == "correct":
        corrections = model["corrections"].copy()
        for label in args.marked:
            w, _ = decode(label)
            corrections[w] = label.lower()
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
