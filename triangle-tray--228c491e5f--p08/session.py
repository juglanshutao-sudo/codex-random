"""Frozen serving plan, response reconciliation, and single-transaction close."""
import csv
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from method import assign, tail, threshold


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def new_file(path):
    """Publish a complete same-filesystem file, refusing an existing destination."""
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".tray-", delete=False) as f:
        scratch = Path(f.name)
    try:
        yield scratch
        os.link(scratch, path)
    finally:
        scratch.unlink(missing_ok=True)


def prepare(path, a, b, people, alpha):
    a, b = a.strip(), b.strip()
    if not a or not b or a == b or any(not s.isprintable() or len(s)>100 for s in (a,b)):
        raise ValueError("样品代号须不同且各含 1–100 个可打印字符")
    try:
        alpha = Fraction(alpha)
    except (ValueError, ZeroDivisionError):
        raise ValueError("显著性水平须为十进制数或分数") from None
    if not 0 < alpha < 1:
        raise ValueError("显著性水平须在 (0,1) 内")
    sid = secrets.token_hex(5).upper()
    trays = [{"card": f"{sid}-{i:03d}", "order": order, "codes": list(codes)}
             for i,(order,codes) in enumerate(assign(people), 1)]
    plan = {"format":1, "id":sid, "opened":timestamp(), "samples":{"A":a,"B":b},
            "alpha":str(alpha), "trays":trays}
    with new_file(path) as scratch, closing(sqlite3.connect(scratch)) as db, db:
        db.execute("CREATE TABLE plan (document TEXT NOT NULL)")
        db.execute("CREATE TABLE sealing (id INTEGER PRIMARY KEY CHECK(id=1), at TEXT NOT NULL, raw BLOB NOT NULL)")
        db.execute("INSERT INTO plan VALUES (?)", (json.dumps(plan,ensure_ascii=False),))
    return plan


def connect(path, writable=False):
    uri = Path(path).resolve().as_uri() + ("?mode=rw" if writable else "?mode=ro")
    return sqlite3.connect(uri,uri=True)


def read_plan(db):
    plan = json.loads(db.execute("SELECT document FROM plan").fetchone()[0])
    if plan["format"] != 1:
        raise ValueError("无法读取该版本的场次")
    return plan


def reconcile(raw, plan):
    lookup = {r["card"]:r for r in plan["trays"]}
    try:
        f = io.StringIO(raw.decode("utf-8-sig"),newline="")
        reader = csv.reader(f, strict=True)
        if next(reader,[]) != ["card","choice"]:
            raise ValueError("CSV 表头应为 card,choice")
        seen, errors, received = set(), [], {}
        for cells in reader:
            line = reader.line_num
            if len(cells) != 2:
                errors.append(f"第 {line} 行：需要两列")
                continue
            card, choice = (x.strip() for x in cells)
            if card in seen:
                errors.append(f"第 {line} 行：重复卡号 {card}")
            seen.add(card)
            if card not in lookup:
                errors.append(f"第 {line} 行：未知卡号 {card}")
            elif choice and choice != "ABSENT" and choice not in lookup[card]["codes"]:
                errors.append(f"第 {line} 行：所选 {choice} 不属于本盘 {card}")
            else:
                received[card] = choice
    except (UnicodeDecodeError,csv.Error) as err:
        raise ValueError(f"需要 UTF-8 格式的 CSV：{err}") from None
    if errors:
        raise ValueError("\n".join(errors))
    return {card: received.get(card, "") for card in lookup}


def counts(returns):
    absent = [card for card,c in returns.items() if c=="ABSENT"]
    missing = [card for card,c in returns.items() if not c]
    return {"valid":len(returns)-len(absent)-len(missing), "absent":absent, "missing":missing}


def check_or_seal(path, input_path, seal, accept_missing):
    raw = Path(input_path).read_bytes()
    with closing(connect(path,writable=seal)) as db, db:
        if seal:
            db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM sealing").fetchone():
            raise ValueError("场次已封存；使用 report 或 archive 查阅")
        plan = read_plan(db)
        status = counts(reconcile(raw,plan))
        if seal:
            if status["missing"] and not accept_missing:
                raise ValueError("以下卡号未收回，核实后加 --accept-missing 封存："+", ".join(status["missing"]))
            db.execute("INSERT INTO sealing VALUES (1,?,?)", (timestamp(),raw))
        return status


def closed(path):
    with closing(connect(path)) as db:
        plan = read_plan(db)
        sealing = db.execute("SELECT at,raw FROM sealing WHERE id=1").fetchone()
    if sealing is None:
        raise ValueError("场次尚未封存；先运行 check 和 seal")
    at,raw = sealing
    returns = reconcile(raw,plan)
    status = counts(returns)
    ledger = []
    correct = 0
    for tray in plan["trays"]:
        order = tray["order"]
        pos = next(i for i,c in enumerate(order) if order.count(c)==1)
        odd = tray["codes"][pos]
        choice = returns[tray["card"]]
        if not choice:
            outcome = "MISSING"
        elif choice == "ABSENT":
            outcome = "ABSENT"
        else:
            outcome = "CORRECT" if choice==odd else "INCORRECT"
            correct += choice==odd
        ledger.append((tray["card"],order,odd,choice,outcome))
    n = status["valid"]
    p = tail(n,correct) if n else None
    alpha = Fraction(plan["alpha"])
    report = {"format":1,"session":plan["id"], "samples":plan["samples"],
              "opened":plan["opened"],"sealed":at,"alpha":str(alpha),"chance":"1/3",
              "invited":len(returns),"valid":n,"absent":len(status["absent"]),
              "missing":len(status["missing"]),"correct":correct,
              "p_exact":str(p) if n else None,"p_value":float(p) if n else None,
              "critical_correct":threshold(n,alpha) if n else None,
              "decision":("difference" if p<=alpha else "insufficient") if n else "no_data",
              "input_sha256":hashlib.sha256(raw).hexdigest()}
    return plan, raw, report, ledger
