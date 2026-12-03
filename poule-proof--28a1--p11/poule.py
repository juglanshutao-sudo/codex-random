#!/usr/bin/env python3
"""击剑小组赛签表复核。运行 python3 poule.py demo。"""
import argparse
import csv
import os
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, groupby
from pathlib import Path
from typing import NamedTuple

ROSTER = "pool seat id name".split()
BOUTS = "pool left right left_score right_score winner state".split()
PAPER = "pool row_seat col_seat mark".split()
BASE = Path(__file__).resolve().parent
RULE = "五分制个人循环小组 / FIE 组织规则 2025-12 o.73"
TOKEN = re.compile(r"[\w][\w.-]*\Z")
SCORE = re.compile(r"[0-5]\Z")


@dataclass(frozen=True)
class Fencer:
    pool: str
    seat: int
    id: str
    name: str


@dataclass(frozen=True)
class Cell:
    mark: str
    own: int
    against: int
    winner: str
    state: str
    line: str
    column: str


class Seed(NamedTuple):
    start: int
    end: int
    status: str
    pool: str
    seat: int
    id: str
    name: str
    victories: int
    bouts: int
    ratio: str
    ts: int
    tr: int
    indicator: int


class Audit:
    def __init__(self):
        self.fencers = {}
        self.seats = {}
        self.groups = defaultdict(list)
        self.cells = {}
        self.paper = {}
        self.issues = []
        self.pairs = {}
        self.seeds = []
        self.differences = set()

    def issue(self, code, source, detail):
        self.issues.append((code, source, detail))

    def rows(self, path, fields, role):
        try:
            with path.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream, strict=True)
                if sorted(reader.fieldnames or []) != sorted(fields):
                    self.issue("HEADER", role, "表头需要 " + ",".join(fields))
                    return
                for record in reader:
                    line = f"{role}:{reader.line_num}"
                    if None in record or None in record.values():
                        self.issue("WIDTH", line, "本行字段数与表头不符")
                        continue
                    yield line, {k: v.strip() for k, v in record.items()}
        except (OSError, UnicodeError, csv.Error) as exc:
            self.issue("READ", role, str(exc))

    def roster(self, path):
        for line, r in self.rows(path, ROSTER, "roster"):
            pool, seat, fid, name = (r[k] for k in ROSTER)
            if not TOKEN.fullmatch(pool) or not TOKEN.fullmatch(fid) or not name:
                self.issue("IDENTITY", line, "组号、ID 或姓名无效")
                continue
            if not re.fullmatch(r"[1-9][0-9]{0,3}", seat):
                self.issue("SEAT", line, "纸表座号须为 1–9999 的整数")
                continue
            f = Fencer(pool, int(seat), fid, name)
            if fid in self.fencers or (pool, f.seat) in self.seats:
                self.issue("DUP_ROSTER", line, "重复 ID 或同组座号 " + fid)
                continue
            self.fencers[fid] = f
            self.seats[pool, f.seat] = f
            self.groups[pool].append(f)
        if not self.groups:
            self.issue("NO_ROSTER", "roster", "没有有效参赛者")
        for pool, members in self.groups.items():
            members.sort(key=lambda f: f.seat)
            if len(members) < 2:
                self.issue("SMALL_POOL", pool, "组内至少需要两人")

    def bouts(self, path):
        for line, r in self.rows(path, BOUTS, "bouts"):
            pool, a, b, sa, sb, winner, state = (r[k] for k in BOUTS)
            if a == b or any(i not in self.fencers or self.fencers[i].pool != pool for i in (a, b)):
                self.issue("PAIR", line, f"检查组号及双方 ID：{pool} {a} / {b}")
                continue
            pair = frozenset((a, b))
            if pair in self.pairs:
                self.issue("DUP_BOUT", line, f"{a} / {b} 已在 {self.pairs[pair]} 登记")
                continue
            self.pairs[pair] = line
            if state not in ("FENCED", "PRIORITY"):
                self.issue("REFER", line, f"{a} / {b} 状态 {state!r}，请裁判按赛事规程处理")
                continue
            if not SCORE.fullmatch(sa) or not SCORE.fullmatch(sb) or winner not in (a, b):
                self.issue("SCORE", line, f"{a} / {b} 须有 0–5 整数得分及明确胜者 ID")
                continue
            own, other = int(sa), int(sb)
            if own == other:
                if state != "PRIORITY" or own == 5:
                    self.issue("TIE_SCORE", line, "同分须为 0–4 且标 PRIORITY，请复核裁判判胜")
                    continue
            elif state != "FENCED" or winner != (a if own > other else b):
                self.issue("WINNER", line, f"{a} {sa}–{sb} {b} 与胜者 {winner} 或状态 {state} 冲突，请查原表")
                continue
            for who, opp, s, t, col in ((a,b,own,other,"left_score"),(b,a,other,own,"right_score")):
                self.cells[who, opp] = Cell(("V" if who == winner else "D") + str(s),
                                            s, t, winner, state, line, col)
        for members in self.groups.values():
            for a, b in combinations(members, 2):
                if frozenset((a.id, b.id)) not in self.pairs:
                    self.issue("MISSING_BOUT", a.pool, f"缺场 {a.id} / {b.id}（纸表 {a.seat}↔{b.seat}）")

    def compare(self, path):
        for line, r in self.rows(path, PAPER, "paper"):
            pool, row, col, mark = (r[k] for k in PAPER)
            if not all(re.fullmatch(r"[1-9][0-9]{0,3}", s) for s in (row, col)):
                self.issue("PAPER_COORD", line, "行列须为有效座号")
                continue
            a, b = (self.seats.get((pool, int(s))) for s in (row, col))
            if not a or not b or a == b:
                self.issue("PAPER_COORD", line, f"{pool}[{row},{col}] 不是本组对手格")
                continue
            key = a.id, b.id
            if key in self.paper:
                self.issue("DUP_PAPER", line, f"同一格已见 {self.paper[key][0]}")
                continue
            mark = mark.upper()
            if mark == "V":
                mark = "V5"
            elif SCORE.fullmatch(mark):
                mark = "D" + mark
            self.paper[key] = line, mark
            cell = self.cells.get(key)
            if not re.fullmatch(r"[VD][0-5]", mark):
                self.issue("PAPER_MARK", line, f"无法识别纸表成绩 {mark!r}")
            elif cell and mark != cell.mark:
                self.differences.add(frozenset((a.id, b.id)))
                self.issue("MISMATCH", line, f"{pool}[{row},{col}] {a.id} 对 {b.id}：纸表 {mark}，"
                           f"逐场重建 {cell.mark}（{cell.line}/{cell.column}）")
        for (a, b), cell in self.cells.items():
            if (a, b) not in self.paper:
                x, y = self.fencers[a], self.fencers[b]
                self.issue("MISSING_CELL", cell.line, f"补查纸表 {x.pool}[{x.seat},{y.seat}] {a} 对 {b}")

    def stats(self, fid, ledger=None):
        ledger = self.cells if ledger is None else ledger
        cells = [cell for (a, b), cell in ledger.items() if a == fid]
        v = sum(c.winner == fid for c in cells)
        ts = sum(c.own for c in cells)
        tr = sum(c.against for c in cells)
        return v, len(cells), ts, tr, ts - tr

    def standings(self, ledger):
        results = []
        scored = []
        for f in self.fencers.values():
            v, m, ts, tr, ind = self.stats(f.id, ledger)
            scored.append(((Fraction(v, m), ind, ts), f, (v,m,ts,tr,ind)))
        scored.sort(key=lambda row: row[0], reverse=True)
        pos = 1
        for _, same in groupby(scored, key=lambda row: row[0]):
            block = list(same)
            end = pos + len(block) - 1
            for _, f, (v,m,ts,tr,ind) in block:
                results.append(Seed(pos, end, "待抽签" if pos != end else "已定", f.pool,
                                   f.seat, f.id, f.name, v, m, f"{v}/{m}", ts, tr, ind))
            pos = end + 1
        return results

    def conflict_impact(self):
        """Compare two internally valid, complete ledgers differing in exactly one bout."""
        if not self.issues:
            return [], ""
        if any(code != "MISMATCH" for code, _, _ in self.issues):
            return [], "有缺项、重复或异常记录。"
        if len(self.differences) != 1:
            return [], f"分歧涉及 {len(self.differences)} 场，无法单独归因。"
        a, b = sorted(next(iter(self.differences)))
        pa, pb = self.paper[a, b], self.paper[b, a]
        ma, mb = pa[1], pb[1]
        if ma[0] == mb[0]:
            return [], "纸格的两侧没有给出唯一胜者。"
        winner = a if ma.startswith("V") else b
        sa, sb = int(ma[1:]), int(mb[1:])
        if (sa == sb == 5 or (sa != sb and winner != (a if sa > sb else b))):
            return [], "纸格的胜者标记与双方比分冲突。"
        paper_ledger = dict(self.cells)
        state = "PRIORITY" if sa == sb else "FENCED"
        paper_ledger[a,b] = Cell(ma,sa,sb,winner,state,pa[0],"mark")
        paper_ledger[b,a] = Cell(mb,sb,sa,winner,state,pb[0],"mark")
        by_paper = {row.id: row for row in self.standings(paper_ledger)}
        rows = []
        for bout in self.standings(self.cells):
            paper = by_paper[bout.id]
            if bout.id not in (a, b) and (bout.start,bout.end) == (paper.start,paper.end):
                continue
            rows.append([self.fencers[a].pool, a, b, self.cells[a,b].line, pa[0], pb[0],
                         f"{self.cells[a,b].mark}/{self.cells[b,a].mark}", f"{ma}/{mb}",
                         bout.id, "当事人" if bout.id in (a,b) else "区间受波及",
                         bout.ratio, paper.ratio, bout.ts, paper.ts, bout.tr, paper.tr,
                         bout.indicator, paper.indicator, bout.start, bout.end, paper.start, paper.end])
        return rows, ""


def write_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def export(audit, dest, inputs):
    write_csv(dest/"issues.csv", ["code","source","detail"], audit.issues)
    scope = "逐场与独立纸格相符" if "paper" in inputs else "仅据逐场输入"
    write_csv(dest/"seeds.csv", "rank_from rank_to status pool seat id name V M V/M TS TR IND evidence".split(),
              [list(row) + [scope] for row in audit.seeds])
    impact, impact_limit = audit.conflict_impact() if "paper" in inputs else ([], "")
    comparison_cols = ("conflict_pool a b bout_source paper_a_source paper_b_source bout_marks paper_marks "
                       "affected_id reason bout_V/M paper_V/M bout_TS paper_TS bout_TR paper_TR "
                       "bout_IND paper_IND bout_rank_from bout_rank_to paper_rank_from paper_rank_to").split()
    write_csv(dest/"comparison.csv", comparison_cols, impact)
    cells = []
    for (a,b), c in audit.cells.items():
        p, q = audit.fencers[a], audit.fencers[b]
        paperline, mark = audit.paper.get((a,b), ("",""))
        cells.append([p.pool,p.seat,q.seat,a,b,c.mark,c.own,c.against,c.winner,c.state,c.line,c.column,paperline,mark])
    write_csv(dest/"cells.csv", "pool row_seat col_seat id opponent mark TS TR winner state bout_line score_column paper_line paper_mark".split(), cells)
    summary = ["击剑小组赛签表复核", RULE, "",
               "输入：" + "  ".join(f"{k}={v}" for k,v in inputs.items()),
               "纸表核对：" + ("逐格复录" if "paper" in inputs else "仅逐场表，尚无独立纸格对照"),
               f"参赛者 {len(audit.fencers)} 人 · 有效场次 {len(audit.cells)//2} · 待查 {len(audit.issues)} 项", ""]
    for i, (pool, members) in enumerate(audit.groups.items(), 1):
        rows = []
        total_ts, total_tr = 0, 0
        for f in members:
            marks = []
            for opp in members:
                cell = audit.cells.get((f.id, opp.id))
                marks.append("×" if f == opp else cell.mark if cell else "?")
            v,m,ts,tr,ind = audit.stats(f.id)
            total_ts += ts
            total_tr += tr
            rows.append([f.seat,f.id,f.name,*marks,v,m,f"{v}/{m}",ts,tr,ind])
        filename = f"pool-{i:02d}.csv"
        write_csv(dest/filename, ["seat","id","name",*(str(f.seat) for f in members),"V","M","V/M","TS","TR","IND"], rows)
        n = len(members)
        summary.append(f"组 {pool} · {filename} · {sum(r[-5] for r in rows)//2}/{n*(n-1)//2} 场 · 总 TS/TR {total_ts}/{total_tr}")
    if audit.issues:
        summary += ["", "封存排位 · 完成更正后，重新对全体小组计算。"]
        summary += [f"  {code}  {src}  {detail}" for code,src,detail in audit.issues]
        if impact:
            summary += ["", f"待查一场 · 两种记录涉及 {len(impact)} 名选手，查证依据见 comparison.csv。",
                        "两边按各自记录演算；决定赛果需核对裁判签表。"]
        elif impact_limit:
            summary.append("未生成单场影响对照：" + impact_limit)
    else:
        summary += ["", "跨组种子依据", "名次区间   ID   姓名   V/M   TS/TR   分差   裁定"]
        for start,end,state,pool,seat,fid,name,v,m,ratio,ts,tr,ind in audit.seeds:
            rank = str(start) if start == end else f"{start}–{end}"
            summary.append(f"  {rank:<8} {fid}  {name}  {ratio}  {ts}/{tr}  {ind:+d}  {state}")
    summary += ["", "逐格来源见 cells.csv；交叉表行代表得分方，列为对手的纸表座号。"]
    report = "\n".join(summary) + "\n"
    (dest/"report.txt").write_text(report, encoding="utf-8")
    return report


def run(roster, bouts, paper, out):
    audit = Audit()
    audit.roster(roster)
    audit.bouts(bouts)
    inputs = {"roster":roster, "bouts":bouts}
    if paper:
        audit.compare(paper)
        inputs["paper"] = paper
    if not audit.issues:
        audit.seeds = audit.standings(audit.cells)
    if out.exists():
        raise ValueError(f"输出目录已存在，请为本次复核指定新目录：{out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    # Reserve the target before writing, then publish the completed files together.
    out.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
            report = export(audit, Path(scratch), inputs)
            os.replace(scratch, out)
    except BaseException:
        if out.is_dir() and not any(out.iterdir()):
            out.rmdir()
        raise
    print(report, end="")
    print(f"文件目录：{out}")
    return 2 if audit.issues else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    check = sub.add_parser("audit", help="复核 CSV 并导出镜像格、排名与来源")
    for name, label in (("roster","名单"),("bouts","逐场成绩"),("paper","独立复录纸格，可选"),("out","新输出目录")):
        check.add_argument("--"+name, type=Path, required=name!="paper", help=label)
    demo = sub.add_parser("demo", help="重演 Alberta 教材的五人小组")
    demo.add_argument("--out", type=Path, help="新输出目录，缺省使用临时目录")
    args = parser.parse_args()
    try:
        if args.action == "demo":
            sample = BASE/"examples/alberta"
            out = args.out or Path(tempfile.mkdtemp(prefix="poule-"))/"audit"
            return run(sample/"roster.csv", sample/"bouts.csv", sample/"paper.csv", out)
        return run(args.roster,args.bouts,args.paper,args.out)
    except (OSError, ValueError) as exc:
        print("无法完成复核：" + str(exc), file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
