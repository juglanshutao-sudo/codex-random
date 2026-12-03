"""Compare multiple planting plans for the same station and paired calendar years."""
import argparse
import csv
import os
import tempfile
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path

from freeze import analyze, load, month_day, numeric, write_csv


@dataclass(frozen=True)
class Plan:
    name: str
    start: tuple
    end: tuple
    threshold: Decimal


@dataclass(frozen=True)
class Outcome:
    row: dict
    gaps: set
    threshold: Decimal

    @property
    def status(self):
        return self.row["window_status"]


def load_plans(path):
    plans, names = [], set()
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source,strict=True)
        fields = reader.fieldnames or []
        if len(set(fields))!=len(fields) or not {"scenario","start","end","threshold_c"}.issubset(fields):
            raise ValueError("plans CSV needs unique scenario,start,end,threshold_c fields")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"plans row {reader.line_num}: inconsistent column count")
            name = row["scenario"].strip()
            if not name or name in names:
                raise ValueError(f"plans row {reader.line_num}: empty or duplicate scenario")
            start, end = month_day(row["start"].strip()), month_day(row["end"].strip())
            if start>end:
                raise ValueError(f"{name}: reversed planting window")
            plans.append(Plan(name,start,end,numeric(row["threshold_c"])))
            names.add(name)
    if len(plans)<2:
        raise ValueError("need at least two named plans; the first is the baseline")
    return plans


def can_freeze_with_other_clear(frozen, clear):
    if clear.status == "freeze" or frozen.status == "clear":
        return False
    if frozen.status == "freeze":
        return True
    # With both assumptions in force, a missing temperature may be low only
    # outside the other window, or between the two thresholds on a shared day.
    return bool(frozen.gaps - clear.gaps) or frozen.threshold > clear.threshold


def paired_range(base, alternative):
    if "not_applicable" in (base.status,alternative.status):
        return None,None
    possible = []
    if can_freeze_with_other_clear(base,alternative):
        possible.append(1)
    if can_freeze_with_other_clear(alternative,base):
        possible.append(-1)
    if (base.status!="freeze" and alternative.status!="freeze") or (base.status!="clear" and alternative.status!="clear"):
        possible.append(0)
    return min(possible),max(possible)


def field_result(year, plan, outcome):
    row = outcome.row
    return dict(year=year,scenario=plan.name,window_status=outcome.status,window_days=row["window_days"],
                observed_freeze_days=row["window_freezes"],unknown_days=row["window_unknown"],
                first_window_freeze=row["first_window_freeze"],first_window_gap=row["first_window_gap"])


def paired_row(year, baseline, other, base, alternative):
    low,high = paired_range(base,alternative)
    decided = {base.status,alternative.status} <= {"clear","freeze"}
    observed = int(alternative.status=="clear")-int(base.status=="clear") if decided else None
    return dict(year=year,baseline=baseline.name,alternative=other.name,base_status=base.status,
                alternative_status=alternative.status,observed_clear_difference=observed,
                possible_min=low,possible_max=high)


def ratio(n,d):
    return n/d if d else None


def tabulate(plans, records, first, last):
    matrix, paired = [], []
    for year in range(first,last+1):
        outcomes = []
        for plan in plans:
            row, daily = analyze(year,records,plan.threshold,plan.start,plan.end)
            gaps = {d["date"] for d in daily if d["in_window"] and d["day_state"]=="unknown"}
            outcome = Outcome(row,gaps,plan.threshold)
            outcomes.append(outcome)
            matrix.append(field_result(year,plan,outcome))
        for plan,outcome in zip(plans[1:],outcomes[1:]):
            paired.append(paired_row(year,plans[0],plan,outcomes[0],outcome))
    singles, contrasts = [], []
    for plan in plans:
        counts = Counter(r["window_status"] for r in matrix if r["scenario"]==plan.name)
        decided=counts["clear"]+counts["freeze"]
        eligible=decided+counts["unknown"]
        singles.append(dict(scenario=plan.name,start="%02d-%02d"%plan.start,end="%02d-%02d"%plan.end,
                            threshold_c=str(plan.threshold),applicable=eligible,clear=counts["clear"],
                            freeze=counts["freeze"],unknown=counts["unknown"],not_applicable=counts["not_applicable"],
                            decided=decided,clear_fraction_decided=ratio(counts["clear"],decided),
                            clear_fraction_min=ratio(counts["clear"],eligible),
                            clear_fraction_max=ratio(counts["clear"]+counts["unknown"],eligible)))
        if plan != plans[0]:
            subset = [r for r in paired if r["alternative"]==plan.name and r["possible_min"] is not None]
            resolved = [r["observed_clear_difference"] for r in subset if r["observed_clear_difference"] is not None]
            contrasts.append(dict(baseline=plans[0].name,alternative=plan.name,common_applicable=len(subset),
                                  common_decided=len(resolved),gained=resolved.count(1),lost=resolved.count(-1),
                                  unchanged=resolved.count(0),observed_clear_rate_change=ratio(sum(resolved),len(resolved)),
                                  min_clear_rate_change=ratio(sum(r["possible_min"] for r in subset),len(subset)),
                                  max_clear_rate_change=ratio(sum(r["possible_max"] for r in subset),len(subset))))
    return matrix,paired,singles,contrasts


def html_report(station, years, singles, contrasts, paired):
    def percent(x):
        return "—" if x is None else f"{x*100:.1f}%"
    def points(x):
        return "—" if x is None else f"{x*100:+.1f}"
    def table(head,rows):
        headers="".join("<th>"+escape(x)+"</th>" for x in head)
        body="".join("<tr>"+"".join("<td>"+escape(str(x))+"</td>" for x in row)+"</tr>" for row in rows)
        return f'<div class="table" tabindex="0"><table><thead><tr>{headers}</tr></thead><tbody>{body}</tbody></table></div>'
    def dl(filename,title):
        return f'<a href="{filename}">{title}</a>'
    labels={"clear":"全程无冻","freeze":"遭冻","unknown":"未知","not_applicable":"不适用"}
    css = """body{margin:2rem auto;padding:0 1rem;max-width:78rem;color:#163b30;background:#f8faf6;font:1rem/1.55 system-ui,sans-serif}
h1{font-size:2rem;line-height:1.2}h2{margin:2.1rem 0 .5rem}.table{overflow:auto}
table{border-collapse:collapse;width:100%;background:white}th,td{text-align:left;padding:.55rem .8rem;border-bottom:1px solid #d4e0d6;white-space:nowrap}
th{color:#214233;background:#e1ecdf}a{color:#195e68}details{margin:1rem 0}summary{cursor:pointer;font-weight:650}p{max-width:68rem}"""
    parts=[f'<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}</style>',
           '<title>试种方案比较</title><main><h1>试种方案比较</h1>',
           f'<p>{escape(station)} · {years[0]}–{years[1]} · 日最低气温低于或等于阈值时记冻日</p>',
           '<h2>各方案的历史结果</h2>',
           table(["方案","试种窗口","阈值 °C","无冻","遭冻","未知","不适用","无冻 / 可判年","适用年无冻比例范围"],
                 [[s["scenario"],s["start"]+" 至 "+s["end"],s["threshold_c"],s["clear"],s["freeze"],s["unknown"],
                   s["not_applicable"],f'{s["clear"]}/{s["decided"]} · {percent(s["clear_fraction_decided"])}',
                   percent(s["clear_fraction_min"])+" 至 "+percent(s["clear_fraction_max"])] for s in singles]),
           '<p>'+dl("scenario-summary.csv","下载方案汇总 CSV")+' · '+dl("scenario-years.csv","查逐年状态、首冻日和首个缺测日")+'</p>',
           f'<h2>相对于「{escape(singles[0]["scenario"])}」的变化</h2>',
           '<p>在双方均可判的相同年份内，比较改用候选方案会增加或减少多少个全程无冻年。右列将共同适用年份中的未知温度纳入，上下界使用同一测站同一天只能有一个真实气温的约束。差值单位为百分点。</p>',
           table(["候选方案","共同可判 / 适用","转为无冻","转为遭冻","状态相同","可判年差值","适用年差值范围"],
                 [[s["alternative"],f'{s["common_decided"]}/{s["common_applicable"]}',s["gained"],s["lost"],s["unchanged"],
                   points(s["observed_clear_rate_change"]),points(s["min_clear_rate_change"])+" 至 "+points(s["max_clear_rate_change"])] for s in contrasts]),
           '<p>'+dl("paired-summary.csv","下载配对汇总 CSV")+' · '+dl("paired-years.csv","下载每年可行差值 CSV")+'</p>']
    for c in contrasts:
        subset=[r for r in paired if r["alternative"]==c["alternative"]]
        parts.append('<details><summary>'+escape(c["alternative"])+' · 逐年核对</summary>'+
                     table(["年","原方案","候选方案","差值下限","差值上限"],
                           [[r["year"],labels[r["base_status"]],labels[r["alternative_status"]],
                             "—" if r["possible_min"] is None else r["possible_min"],
                             "—" if r["possible_max"] is None else r["possible_max"]] for r in subset])+'</details>')
    return "".join(parts)+"</main></html>\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("plans",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--from-year",type=int)
    parser.add_argument("--to-year",type=int)
    args=parser.parse_args()
    try:
        if any(y is not None and not 1<=y<=9999 for y in (args.from_year,args.to_year)):
            raise ValueError("years must be in 1..9999")
        if args.from_year and args.to_year and args.from_year>args.to_year:
            raise ValueError("from-year must be on or before to-year")
        if args.output.exists():
            raise ValueError(f"output already exists: {args.output}")
        plans=load_plans(args.plans)
        station,records=load(args.input,args.from_year,args.to_year)
        years=(args.from_year or min(records).year,args.to_year or max(records).year)
        matrix,paired,singles,contrasts=tabulate(plans,records,*years)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent,prefix=".compare-") as temp:
            stage=Path(temp)/"results"
            stage.mkdir()
            for filename,rows in [("scenario-years.csv",matrix),("paired-years.csv",paired),
                                  ("scenario-summary.csv",singles),("paired-summary.csv",contrasts)]:
                output = [dict(station=station,from_year=years[0],to_year=years[1],**row) for row in rows]
                write_csv(stage/filename,output)
            (stage/"comparison.html").write_text(html_report(station,years,singles,contrasts,paired),encoding="utf-8")
            os.rename(stage,args.output)
        print(f"{station}: {len(plans)} plans, {len(contrasts)} paired comparisons, {years[0]}–{years[1]}. {args.output}")
    except (ValueError,InvalidOperation,OSError,csv.Error,argparse.ArgumentTypeError) as ex:
        parser.exit(2,f"compare: {ex}\n")

if __name__=="__main__":
    main()
