#!/usr/bin/env python3
"""面团水温校准簿。以同一工艺的出缸实测值推算下一锅水温。"""
import argparse
from contextlib import closing, contextmanager
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys

from baking import ORIGIN_LABELS, clean, difference, fields, fmt, friction, key, plan, profile, run_record, ticket

FORMAT = "mixwater.book.v1"
ROOT = Path(__file__).resolve().parent


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False)


@contextmanager
def book(path, write):
    new = not Path(path).exists()
    if new and not write:
        raise ValueError("找不到该账簿，请先用 profile 建工艺，或用 import 导入备份")
    with closing(sqlite3.connect(path, timeout=8)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            if db.execute("PRAGMA application_id").fetchone()[0] == 0 and write:
                if db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                    raise ValueError("所选文件不是面团水温校准簿")
                db.execute("CREATE TABLE profiles (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
                db.execute("CREATE TABLE runs (pid TEXT REFERENCES profiles(id), id TEXT, body TEXT NOT NULL, PRIMARY KEY(pid,id))")
                db.execute("PRAGMA application_id=1297566785")
                db.execute("PRAGMA user_version=1")
            if db.execute("PRAGMA application_id").fetchone()[0] != 1297566785 or db.execute("PRAGMA user_version").fetchone()[0] != 1:
                raise ValueError("账簿格式或版本无法识别")
            yield db


def find_group(db, pid):
    row = db.execute("SELECT body FROM profiles WHERE id=?", (key(pid),)).fetchone()
    if not row:
        raise ValueError(f"没有工艺 {pid}，请用 list 查看工艺或用 profile 新建")
    return json.loads(row[0])


def all_groups(db):
    return [json.loads(r[0]) for r in db.execute("SELECT body FROM profiles ORDER BY id")]


def history(db, pid):
    return [json.loads(r[0]) for r in db.execute("SELECT body FROM runs WHERE pid=? ORDER BY id", (pid,))]


def save(db, table, obj, pid=None):
    if table == "profiles":
        where, values = "id=?", (obj["id"],)
    else:
        where, values = "pid=? AND id=?", (pid, obj["id"])
    existing = db.execute(f"SELECT body FROM {table} WHERE {where}", values).fetchone()
    if existing:
        if obj != json.loads(existing[0]):
            raise ValueError(f"已有不同内容的 {obj['id']}，本次写入已取消。请核对 ID。")
        return 0
    params = values + (encode(obj),)
    db.execute(f"INSERT INTO {table} VALUES ({','.join('?' for _ in params)})", params)
    return 1


def snapshot(db):
    return {"format": FORMAT, "groups": [{"profile": g, "runs": history(db, g["id"])} for g in all_groups(db)]}


def unique_keys(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"JSON 中重复的字段 {k}")
        obj[k] = v
    return obj


def load_file(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def restore(db, doc):
    fields(doc, ("format", "groups"))
    if doc["format"] != FORMAT or not isinstance(doc["groups"], list):
        raise ValueError("备份格式应为 mixwater.book.v1，groups 应为列表")
    new_groups = new_runs = 0
    for entry in doc["groups"]:
        fields(entry, ("profile", "runs"))
        g = profile(entry["profile"])
        new_groups += save(db, "profiles", g)
        if not isinstance(entry["runs"], list):
            raise ValueError(f"{g['id']} 的 runs 应为列表")
        for raw in entry["runs"]:
            row = run_record(raw, g["mode"])
            new_runs += save(db, "runs", row, g["id"])
    return {"added_profiles": new_groups, "added_runs": new_runs}


def arg_parser():
    p = argparse.ArgumentParser(description=__doc__, epilog="例：python3 mixwater.py demo")
    p.add_argument("--book", default="mixwater.sqlite", help="SQLite 账簿路径（默认 mixwater.sqlite）")
    p.add_argument("--json", action="store_true", help="输出 JSON；放在子命令前")
    subs = p.add_subparsers(dest="command", required=True)
    subs.add_parser("demo", help="用已发表的夏季法棍试拌开一张用水单")
    g = subs.add_parser("profile", help="新建工艺；设备、速度、时间、面量或配方改变时另建")
    g.add_argument("id")
    g.add_argument("--mode", required=True, choices=("straight", "preferment"))
    for field, desc in [("recipe", "配方"), ("mixer", "设备或手揉"), ("schedule", "各档速度和时长"), ("load", "面团量")]:
        g.add_argument("--" + field, required=True, help=desc)
    subs.add_parser("list", help="列出工艺及当前记录数")
    h = subs.add_parser("history", help="查看单一工艺的原始读数、单位和反算因子")
    h.add_argument("profile")
    r = subs.add_parser("record", help="保存一次实测；重复同一条目可安全重试")
    r.add_argument("profile")
    r.add_argument("id", help="此工艺内唯一的批号")
    r.add_argument("--on", default=date.today().isoformat(), help="实测日期 YYYY-MM-DD，默认为本地当天")
    r.add_argument("--note", help="温度计、测量位置或备注")
    q = subs.add_parser("plan", help="按同工艺历史开下一锅用水单")
    q.add_argument("profile")
    q.add_argument("--available", type=float, nargs=2, metavar=("LOW", "HIGH"), help="可取得的最低、最高水温")
    for sub in [r,q]:
        sub.add_argument("--unit", required=True, choices=("C", "F"), help="本次所有读数的温标")
        sub.add_argument("--room", required=True, type=float, help="室温")
        sub.add_argument("--flour", required=True, type=float, help="粉温")
        sub.add_argument("--preferment", type=float, help="种温，预发酵种工艺必填")
    r.add_argument("--water", required=True, type=float, help="实际用水温度")
    r.add_argument("--actual", required=True, type=float, help="搅拌结束即测的出缸温度")
    q.add_argument("--target", required=True, type=float, help="目标出缸温度")
    subs.add_parser("export", help="将完整 JSON 备份输出到标准输出")
    i = subs.add_parser("import", help="校验后将备份合并到账簿，冲突时整份回滚")
    i.add_argument("file")
    return p


def handle(a):
    cmd = a.command
    if cmd == "demo":
        with book(":memory:", True) as db:
            restore(db, load_file(ROOT / "examples" / "published.json"))
            pid = "summer-baguettes"
            report = plan(find_group(db,pid), history(db,pid), {"room":73,"flour":73,"preferment":76,"target":77}, "F", (60,70))
            return report, ticket(report)
    with book(a.book, cmd in ("import", "record", "profile")) as db:
        if cmd == "profile":
            g = profile({k: getattr(a,k) for k in ("id","mode","recipe","mixer","schedule","load")} | {"origin": "local"})
            added = save(db, "profiles", g)
            return g, f"{g['id']}   " + ("工艺已保存。" if added else "工艺已存在，内容一致。")
        if cmd == "list":
            rows = [dict(g, sample_count=db.execute("SELECT COUNT(*) FROM runs WHERE pid=?", (g["id"],)).fetchone()[0]) for g in all_groups(db)]
            return rows, "\n".join(f"{g['id']}  {g['sample_count']} 锅  {g['recipe']}  {g['mode']}  {g['mixer']} · {g['schedule']} · {g['load']}  {ORIGIN_LABELS[g['origin']]}" for g in rows) or "账簿暂无工艺。"
        if cmd == "import":
            result = restore(db, load_file(a.file))
            return result, f"新增 {result['added_profiles']} 项工艺，{result['added_runs']} 锅。"
        if cmd == "export":
            data = snapshot(db)
            return data, json.dumps(data, ensure_ascii=False, indent=2)
        g = find_group(db, a.profile)
        if cmd == "history":
            records = [dict(r, factor_delta=clean(difference(friction(r, g["mode"]), r["unit"]))) for r in history(db, a.profile)]
            lines = [f"{g['recipe']} / {g['id']} / {ORIGIN_LABELS[g['origin']]}",
                     "批号  日期  室温  粉温  种温  用水  出缸  温标  因子"]
            for r in records:
                note = "  " + r["note"] if r.get("note") else ""
                readings = "  ".join(fmt(r[k]) if k in r else "—" for k in ("room","flour","preferment","water","actual"))
                lines.append(f"{r['id']}  {r.get('on','—')}  {readings}  °{r['unit']}  {fmt(r['factor_delta'])} Δ°{r['unit']}{note}")
            return {"profile":g,"runs":records}, "\n".join(lines)
        inputs = {k: getattr(a,k) for k in ("room", "flour", "preferment") if getattr(a,k) is not None}
        if cmd == "record":
            if g["origin"] != "local":
                raise ValueError("参考工艺保留其原始来源。请用 profile 为自己的实测新建工艺。")
            row = run_record(inputs | {k: getattr(a,k) for k in ("id","on","note","unit","water","actual") if getattr(a,k) is not None}, g["mode"])
            added = save(db, "runs", row, a.profile)
            factor = clean(difference(friction(row,g["mode"]), a.unit))
            return {"profile_id":g["id"],"run":row,"added":bool(added),"factor_delta":factor}, f"{row['id']}   " + ("已保存" if added else "已存在") + f"   摩擦因子 {fmt(factor)} Δ°{a.unit}"
        report = plan(g, history(db,g["id"]), inputs | {"target":a.target}, a.unit, a.available)
        return report, ticket(report)


def main():
    a = arg_parser().parse_args()
    try:
        obj, display = handle(a)
        print(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) if a.json else display)
    except (ValueError, OSError, sqlite3.Error, OverflowError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False) if a.json else f"无法完成：{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
