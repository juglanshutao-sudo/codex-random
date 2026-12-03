"""Cell Volume Desk — CIF scalar review and traceable one-field correction."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from cif_input import TAGS, number, parse
from volume import review


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def snapshot(text, blocks, model):
    return {"schema": "cell-volume-desk/1", "sha256": hashlib.sha256(text.encode()).hexdigest(),
            "blocks": [review(k, b, model) for k, b in blocks.items()]}


def show(report):
    def fmt(v):
        return "未知" if v is None else f"{v:.9g}"
    for r in report["blocks"]:
        print(f"\ndata_{r['block']}  ·  {r['status']}")
        if r["status"] != "calculated":
            print(r["message"])
        if "fields" in r:
            print("字段                  CIF 原值              单位      s.u.        位置")
            for f in r["fields"].values():
                pos = f"L{f['line']}:{f['column']}" if f['line'] else "缺失"
                print(f"{f['tag']:<21} {f['raw'] or '—':<20} {f['unit']:<6} {fmt(f['su']):<11} {pos}")
        if r["status"] != "calculated":
            continue
        print(f"计算体积  {fmt(r['volume_A3'])} Å³    标准不确定度  {fmt(r['su_A3'])} Å³")
        print(f"申报减计算  {fmt(r['declared_minus_calculated_A3'])} Å³   "
              f"申报 s.u. 减模型 s.u.  {fmt(r['declared_su_minus_model_A3'])} Å³")
        print(f"模型依据  {r['model']['source']}")
        for term in r["variance_terms"]:
            group = "=".join(term['parameters'])
            hint = "（固定）" if term.get('fixed') else ""
            print(f"  {group:<18} 导数 {fmt(term['derivative'])} {term['unit']}    "
                  f"方差 {fmt(term['variance_A6'])} Å⁶ {hint}")
        for cross in r['covariance_terms']:
            a, b = cross["parameters"]
            print(f"  {a} × {b}    ρ {cross['rho']}    交叉方差 {fmt(cross['covariance_term_A6'])} Å⁶")
        c1, c2 = r['CELLV01'], r['CELLV02']
        print(f"CELLV01  {c1['level']}   申报/计算 {fmt(c1['ratio'])}")
        print(f"CELLV02  {c2['level']}   独立项参照 {fmt(c2['independent_su_A3'])} Å³    "
              f"|Δs.u.| {fmt(c2['dsuv_A3'])} Å³")


def selected(blocks, block):
    if not block:
        return blocks
    for name in blocks:
        if block.lower() == name.lower():
            return {name: blocks[name]}
    raise ValueError(f"找不到数据块 {block}；可选 " + ", ".join(blocks))


def correct(args, source, blocks, model):
    name, fields = next(iter(blocks.items()))
    field, sep, value = args.set.partition("=")
    if not sep or field not in TAGS:
        raise ValueError("修正格式如 volume=1267.74(10)，允许 " + ", ".join(TAGS))
    if number(value)[0] is None:
        raise ValueError("修正值需要明确的名义数值")
    token = fields.get(field)
    if token is None:
        raise ValueError(f"{TAGS[field]} 尚无可替换的字段，请先在源文件补充")
    if token.text == value:
        raise ValueError("修正值与原文相同")
    before = snapshot(source, blocks, model)
    new_source = source[:token.offset] + value + source[token.offset + len(token.text):]
    after = snapshot(new_source, selected(parse(new_source), name), model)
    if after["blocks"][0]["status"] != "calculated":
        raise ValueError("修正后仍无法复算：" + after["blocks"][0]["message"])
    delta = {"block": name, "field": TAGS[field], "line": token.line, "column": token.column,
             "from": token.text, "to": value, "before": before["sha256"], "after": after["sha256"]}
    dest = args.out
    if dest.exists() or dest.is_symlink():
        raise ValueError(f"{dest} 已存在，请选择新目录")
    # Build the entire bundle in a sibling directory before publishing it.
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        package = Path(temp)/"revision"
        package.mkdir()
        for filename, text in {"corrected.cif": new_source, "before.json": json_text(before),
                               "after.json": json_text(after), "change.json": json_text(delta)}.items():
            (package/filename).write_bytes(text.encode())
        package.rename(dest)
    show(after)
    print(f"\n已保存修订包  {dest}")


def main():
    cli = argparse.ArgumentParser(description="以 CIF 原文定位晶胞体积和不确定度差异")
    sub = cli.add_subparsers(dest="command", required=True)
    for cmd, help_ in [("list", "列出块名"), ("review", "复核全部或选定数据块"), ("correct", "修正一处并保存前后结果")]:
        p = sub.add_parser(cmd, help=help_, description=help_)
        p.add_argument("cif", type=Path)
        if cmd == "list":
            continue
        p.add_argument("--block", required=cmd == "correct", help="data_ 后面的块名")
        p.add_argument("--model", type=Path, help="单块约束模型 JSON，需同时给出 --block")
        if cmd == "review":
            p.add_argument("--json", action="store_true", help="在标准输出写出完整 JSON")
        else:
            p.add_argument("--set", required=True, help="例如 'volume=1267.74(10)'")
            p.add_argument("--out", type=Path, required=True, help="新的修订包目录")
    args = cli.parse_args()
    try:
        source = args.cif.read_bytes().decode("utf-8")
        blocks = parse(source)
        if args.command == "list":
            print("\n".join(blocks))
            return 0
        blocks = selected(blocks, args.block)
        model = None
        if args.model:
            if not args.block:
                raise ValueError("请用 --block 指定约束模型适用的数据块")
            model = json.loads(args.model.read_text(encoding="utf-8"))
            if not isinstance(model, dict):
                raise ValueError("模型 JSON 顶层需为对象")
        if args.command == "correct":
            correct(args, source, blocks, model)
            return 0
        report = snapshot(source, blocks, model)
        if args.json:
            print(json_text(report), end="")
        else:
            show(report)
        return 0 if all(r["status"] == "calculated" for r in report["blocks"]) else 1
    except (ValueError, OSError) as exc:
        print(f"复核未完成：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
