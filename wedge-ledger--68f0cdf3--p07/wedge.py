#!/usr/bin/env python3
"""离线感光楔账本 CLI。"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from core import InputError, analyze
from render import report, summary, svg

SCHEMA = "wedge-ledger/2"
PREVIOUS_SCHEMA = "wedge-ledger/1"
SCALES = {"relative": "相对 logH", "lux-seconds": "以 1 lx·s 为基准的 logH"}


def checksum(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def evaluate(source, settings, *, legacy=False):
    for key in ("name", "base_source", "base", "scale"):
        val = settings.get(key)
        if not isinstance(val, str) or not val.strip() or any(ord(c) < 32 for c in val):
            raise InputError(f"设置 {key} 需要单行非空文本")
    if settings["scale"] not in SCALES.values():
        raise InputError("未知曝光坐标系")
    for key in ("targets", "gradient"):
        vals = settings.get(key)
        if not isinstance(vals, list) or not vals or not all(isinstance(v, str) for v in vals):
            raise InputError(f"设置 {key} 需要非空数值列表")
    if len(settings["gradient"]) != 2:
        raise InputError("需要两个梯度端点")
    calibration = settings.get("calibration")
    if "calibration" in settings:
        if (not isinstance(calibration, dict)
                or not isinstance(calibration.get("csv"), str)
                or not isinstance(calibration.get("incident_logH"), str)):
            raise InputError("账本缺少楔校准表或无遮挡曝光")
        if checksum(calibration["csv"]) != calibration.get("sha256"):
            raise InputError("楔校准表校验失败")
    return analyze(source, settings["base"], settings["targets"], settings["gradient"], calibration, legacy=legacy)


def bundle(source, settings, schema=SCHEMA):
    return {"schema": schema, "settings": settings, "csv": source, "sha256": checksum(source),
            "result": evaluate(source, settings, legacy=(schema == PREVIOUS_SCHEMA))}


def export(folder, session):
    cfg, result = session["settings"], session["result"]
    files = {"report.md": report(cfg, result, session["sha256"]), "curve.svg": svg(cfg, result),
             "session.json": json.dumps(session, ensure_ascii=False, indent=2) + "\n"}
    folder.mkdir(parents=True, exist_ok=False)
    written = []
    try:
        # A complete session becomes visible only after its reports have been written.
        for name, data in files.items():
            with NamedTemporaryFile(dir=folder, mode="w", encoding="utf-8", delete=False) as f:
                tmp = Path(f.name)
                written.append(tmp)
                f.write(data)
            dest = folder / name
            tmp.replace(dest)
            written[-1] = dest
    except BaseException:
        for path in written:
            path.unlink(missing_ok=True)
        if not any(folder.iterdir()):
            folder.rmdir()
        raise


def reopen(path):
    session = json.loads(path.read_bytes().decode("utf-8"))
    if not isinstance(session, dict) or session.get("schema") not in (SCHEMA, PREVIOUS_SCHEMA):
        raise InputError("无法识别账本版本")
    if not isinstance(session.get("csv"), str) or not isinstance(session.get("settings"), dict):
        raise InputError("账本缺少原始读数或设置")
    if checksum(session["csv"]) != session.get("sha256"):
        raise InputError("CSV 校验失败")
    expected = bundle(session["csv"], session["settings"], session["schema"])
    if expected["result"] != session.get("result"):
        raise InputError("保存结果和重算结果不一致")
    if session["schema"] == PREVIOUS_SCHEMA:
        return bundle(session["csv"], session["settings"])
    return expected


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    run = commands.add_parser("analyze", help="导入 CSV 并建立新账本")
    run.add_argument("csv", type=Path)
    run.add_argument("--name", default="感光楔试片")
    run.add_argument("--scale", choices=SCALES, required=True)
    run.add_argument("--wedge", type=Path, help="按阶梯名配对的楔校准 CSV，列为 step,wedge_density")
    run.add_argument("--incident-logh", help="未覆盖楔片时的入射 logH，须与 --wedge 一起使用")
    run.add_argument("--base", required=True, help="片基加灰雾密度")
    run.add_argument("--base-source", required=True, help="填写测量部位或估计方法")
    run.add_argument("--target", nargs="+", required=True, help="一个或多个目标净密度")
    run.add_argument("--gradient", nargs=2, required=True, metavar=("LOW", "HIGH"))
    run.add_argument("--out", type=Path, required=True, help="新建输出目录")
    read = commands.add_parser("reopen", help="脱离原文件，复算并读取已保存账本")
    read.add_argument("session", type=Path)
    read.add_argument("--out", type=Path, help="重建报告到新的目录")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "analyze":
            source = args.csv.read_bytes().decode("utf-8")
            cfg = {"name": args.name, "scale": SCALES[args.scale], "base": args.base,
                   "base_source": args.base_source, "targets": args.target, "gradient": args.gradient}
            if (args.wedge is None) != (args.incident_logh is None):
                raise InputError("--wedge 与 --incident-logh 必须一起提供")
            if args.wedge is not None:
                wedge_csv = args.wedge.read_bytes().decode("utf-8")
                cfg["calibration"] = {"csv": wedge_csv, "sha256": checksum(wedge_csv),
                                      "incident_logH": args.incident_logh}
            session = bundle(source, cfg)
        else:
            session = reopen(args.session)
        if args.out is not None:
            export(args.out, session)
        print(summary(session["settings"], session["result"]))
        return 0
    except (InputError, ValueError, OSError, csv.Error) as exc:
        print(f"错误 · {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
