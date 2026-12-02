"""Train, inspect and export using the Python standard library alone."""
import argparse
import json
import sys
from pathlib import Path

from model import DEFAULT_MODEL, FAMILIES, load, rows, save, train
from verdict import BOMS, LIMIT, analyze, readable

SUPPORTED = sorted({enc for options in FAMILIES.values() for enc in options} | {enc for enc, _ in BOMS})


def read_input(path):
    with path.open("rb") as handle:
        data = handle.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError(f"输入超过 {LIMIT} 字节")
    return data


def show(v):
    print(f'{v["status"]}  {v["reason"]}')
    for idx, row in enumerate(v["groups"], 1):
        score = f'  {row["bits_per_byte"]:.3f} bit/B  {row["score_profile"]}' if "bits_per_byte" in row else ""
        print(f'{idx}. {", ".join(row["encodings"])}{score}\n   {row["preview"]}')
    if v.get("margin") is not None:
        print(f'前两种译文差距 {v["margin"]:.3f} bit/B')
    for w in v["evidence"]:
        edge = f'  支持首选 {w["advantage_bits"]:+.2f} bit' if "advantage_bits" in w else ""
        print(f'[{w["start"]},{w["end"]}) {w["hex"]}{edge}')
    for risk in v.get("risks", []):
        span = f'[{risk["start"]},{risk["end"]})'
        if risk["kind"] == "low_information":
            print(f'{span} 分布熵 {risk["entropy_bits"]:.3f} bit，只有 {risk["distinct_bytes"]} 种字节值')
        else:
            print(f'{span} 局部候选 {", ".join(risk["encodings"])}，'
                  f'比整篇译法在本段少 {risk["gain_bits_per_byte"]:.2f} bit/B')
            print(f'  局部  {risk["preview"]}\n  整篇  {risk["global_preview"]}')
    for x in v["excluded"]:
        pos = f' [{x["start"]},{x["end"]})' if "start" in x else ""
        print(f'× {x["encoding"]}  {x["reason"]}{pos}')


def main():
    p = argparse.ArgumentParser(description="字节译判台 · 遗失编码的文本复核")
    cmd = p.add_subparsers(dest="cmd", required=True)
    t = cmd.add_parser("train", help="用随附训练集重建模型")
    t.add_argument("--output", type=Path, default=DEFAULT_MODEL)
    q = cmd.add_parser("inspect", help="比较译文并显示字节证据")
    q.add_argument("file", type=Path)
    q.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    q.add_argument("--json", action="store_true")
    e = cmd.add_parser("export", help="用人工指定编码生成新 UTF-8 文件")
    e.add_argument("file", type=Path)
    e.add_argument("--encoding", choices=SUPPORTED, required=True)
    e.add_argument("--output", type=Path, required=True)
    e.add_argument("--bytes", nargs=2, type=int, metavar=("START", "END"),
                   help="仅导出原始字节区间 [START, END)")
    a = p.parse_args()
    try:
        if a.cmd == "train":
            raw = train(rows())
            save(raw, a.output)
            print("训练完成", len(raw["counts"]), "个语言/编码模型", raw["train_sha256"])
        elif a.cmd == "inspect":
            answer = analyze(read_input(a.file), load(a.model))
            if a.json:
                print(json.dumps(answer, ensure_ascii=False, indent=2))
            else:
                show(answer)
        else:
            data = read_input(a.file)
            if a.bytes is not None:
                start, end = a.bytes
                if not 0 <= start < end <= len(data):
                    raise ValueError(f"区段必须满足 0 ≤ START < END ≤ {len(data)}")
                data = data[start:end]
            decoded = data.decode(a.encoding, errors="strict")
            if not readable(decoded):
                raise ValueError("复核译文含控制字符")
            with a.output.open("xb") as dest:
                dest.write(decoded.encode("utf-8"))
            print("已保存", a.output)
    except (OSError, ValueError, KeyError) as exc:
        p.exit(2, f"错误：{exc}\n")


if __name__ == "__main__":
    main()
