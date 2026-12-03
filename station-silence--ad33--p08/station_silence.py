#!/usr/bin/env python3
"""CLI for coverage-aware GHCN-Daily missing-record reports."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from ghcn_gap import (ELEMENT, REASONS, STATION, analyze_station, clipped,
                      complement, identifier, load_coverage, load_records, ordinal, span)
from overlap import overlap


GAP_FIELDS = ["id","station","element","start","end","days","left_censored","right_censored",
              "duration_kind",*[r+"_days" for r in REASONS]]
SUMMARY_FIELDS = ["station","element","covered_days","unknown_days","valid_days","valid_zero_days",
                  "flagged_value_days","gap_days",*[r+"_days" for r in REASONS]]


def csv_file(target, fields, rows):
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def json_lines(target, rows):
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def gap_result(gap):
    left, right = gap["left_censored"], gap["right_censored"]
    return {**{k:gap[k] for k in ("id","station","element")}, **span(gap["a"],gap["b"]),
            "left_censored":int(left), "right_censored":int(right),
            "duration_kind":"lower_bound" if left or right else "exact",
            **{r+"_days":gap["reasons"][r] for r in REASONS}}


def produce(args, target):
    window = ordinal(args.start),ordinal(args.end)
    if window[0] > window[1]:
        raise ValueError("观察开始日晚于结束日")
    if min(args.min_stations,args.min_days) < 1:
        raise ValueError("站数和天数阈值都须为正整数")
    elements = sorted({identifier(e,ELEMENT,"要素") for e in args.element})
    selected = {identifier(s,STATION,"站号") for s in args.station}
    declared, coverage_source = load_coverage(args.coverage)
    records, discovered, sources = load_records(args.files, elements, selected, window)
    stations = sorted(selected or discovered.union(s for s,_ in declared))
    if not stations:
        raise ValueError("无可识别站点，可通过 --station 指定预期站号")
    summaries, unknowns, all_gaps, details, all_events, insufficient = [],[],[],[],[],[]
    sensitivity = [] if args.leave_one_out else None
    for element in elements:
        gaps, coverage = [],{}
        for station in stations:
            raw = [window] if args.assume_window else declared.get((station,element),[])
            known = clipped(raw, window)
            coverage[station] = known
            for a,b in complement(known, window):
                unknowns.append({"station":station,"element":element,**span(a,b),
                                 "reason":"outside_declared_ranges" if raw else "no_declared_range"})
            rows, pieces, summary = analyze_station(station,element,known,window,records,args.quality)
            summaries.append(summary)
            gaps.extend(rows)
            details.extend({**p["detail"],**span(p["a"],p["b"])} for p in pieces)
        events,shortages = overlap(element,window,coverage,gaps,args.min_stations,args.min_days, sensitivity=sensitivity)
        all_events.extend(events)
        insufficient.extend(shortages)
        all_gaps.extend(gap_result(g) for g in gaps)
    csv_file(target/"station_summary.csv",SUMMARY_FIELDS,summaries)
    csv_file(target/"station_gaps.csv",GAP_FIELDS,all_gaps)
    csv_file(target/"unknown_coverage.csv",["station","element","start","end","days","reason"],unknowns)
    csv_file(target/"insufficient_coverage.csv",["element","start","end","days","covered_count","covered_stations"],insufficient)
    json_lines(target/"events.jsonl",all_events)
    json_lines(target/"gap_evidence.jsonl",details)
    manifest = {"schema_version":1, "window":span(*window), "elements":elements, "stations":stations,
                "min_stations":args.min_stations, "min_days":args.min_days, "quality":args.quality,
                "coverage_mode":"declared" if args.coverage else ("assumed_window" if args.assume_window else "unknown"),
                "coverage_source":coverage_source, "data_sources":sources, "station_gap_count":len(all_gaps),
                "event_count":len(all_events), "unknown_station_intervals":len(unknowns),
                "insufficient_intervals":len(insufficient)}
    if sensitivity is not None:
        json_lines(target / "station_sensitivity.jsonl", sensitivity)
        manifest["station_sensitivity"] = "station_sensitivity.jsonl"
    (target/"analysis.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return manifest


def parser():
    command = argparse.ArgumentParser(description="在有覆盖依据的日期内查找 GHCN-Daily 单站及多站记录缺口。")
    command.add_argument("files", nargs="+", help="一份或多份原始定宽 .dly")
    command.add_argument("--element",required=True,action="append",help="4 字符要素；可重复，例如 PRCP")
    command.add_argument("--station",action="append",default=[], help="只分析指定 11 字符站号；可重复")
    command.add_argument("--start", required=True, help="共用窗口开始日 YYYY-MM-DD，含当天")
    command.add_argument("--end", required=True, help="共用窗口结束日 YYYY-MM-DD，含当天")
    coverage = command.add_mutually_exclusive_group()
    coverage.add_argument("--coverage",help="逐站逐要素的 station,element,start,end CSV")
    coverage.add_argument("--assume-window",action="store_true",help="明确声明所选站点与要素应覆盖整个窗口")
    command.add_argument("--quality",choices=["reject","keep"], default="reject",help="非空 QFLAG 判为缺口 (reject) 或接受 (keep)")
    command.add_argument("--min-stations",type=int,default=2,help="事件所需同时缺测站数，默认 2")
    command.add_argument("--min-days",type=int,default=1,help="连续达到阈值的最短天数，默认 1")
    command.add_argument("--leave-one-out", action="store_true", help="每个共同事件逐一剔除组内测站，复算区间及边界")
    command.add_argument("--out",type=Path,required=True,help="新建报告目录")
    return command


def main():
    args = parser().parse_args()
    stage = None
    try:
        if os.path.lexists(args.out):
            raise ValueError(f"输出路径已存在 {args.out}，请指定新目录")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        stage = Path(tempfile.mkdtemp(prefix=".station-silence-",dir=args.out.parent))
        result = produce(args,stage)
        os.rename(stage,args.out)
        stage = None
    except (OSError,ValueError,csv.Error) as error:
        print(f"输入或输出错误：{error}",file=sys.stderr)
        return 2
    finally:
        if stage is not None:
            shutil.rmtree(stage)
    print(f"{len(result['stations'])} 站 · {len(result['elements'])} 个要素 · "
          f"{result['station_gap_count']} 个站点缺口 · {result['event_count']} 起共同事件 → {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
