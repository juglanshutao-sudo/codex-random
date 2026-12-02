"""Versioned model and review storage."""
from contextlib import closing
import json
import math
import os
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile

from aligner import NULL, SCHEMA, digest


def save_model(path, model):
    """Publish a complete new file, even when two training processes race."""
    path = Path(path)
    with NamedTemporaryFile("w", encoding="utf8", dir=path.parent, delete=False) as out:
        temp = out.name
        try:
            json.dump(model, out, ensure_ascii=False, sort_keys=True, allow_nan=False)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
            os.link(temp, path)
        except FileExistsError as exc:
            raise ValueError(f"文件已存在，请选一个新模型路径：{path}") from exc
        finally:
            os.unlink(temp)


def load_model(path):
    with open(path, encoding="utf8") as source:
        model = json.load(source)
    try:
        if model["schema"] != SCHEMA:
            raise ValueError("模型格式或版本不支持")
        ids = model["train_pair_ids"]
        if not isinstance(ids, list) or not ids or not all(
            isinstance(key, str) and re.fullmatch(r"[0-9a-f]{64}", key) for key in ids
        ):
            raise ValueError("训练句对指纹必须是 64 位小写十六进制 SHA-256")
        count = model["sentence_count"]
        if type(count) is not int or len(ids) > count or len(set(ids)) != len(ids):
            raise ValueError("训练句数与去重指纹清单不一致")
        steps = model["iterations"]
        if type(steps) is not int or not 1 <= steps <= 200:
            raise ValueError("非法训练轮数")
        for name, other in [("forward", "reverse"), ("reverse", "forward")]:
            history = model["log_likelihood"][name]
            if (not isinstance(history, list) or len(history) != steps + 1
                    or not all(type(x) in (int, float) and math.isfinite(x) for x in history)):
                raise ValueError(f"{name} 对数似然轨迹须含初值和每一轮的有限数值")
            table = model[name]
            target_vocab = set(model[other]) - {NULL}
            if not target_vocab or set(table[NULL]) != target_vocab:
                raise ValueError("两个方向的词表不一致")
            for row in table.values():
                if (not row or not set(row) <= target_vocab
                        or not all(type(p) in (int, float) and math.isfinite(p)
                                   and 0 <= p <= 1 for p in row.values())
                        or not math.isclose(sum(row.values()), 1, abs_tol=1e-9)):
                    raise ValueError("词汇概率行未归一化或含非法值")
    except (KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError("模型结构缺失或损坏") from exc
    return model


STORE_ID = 0x57504131
CREATE_HISTORY = """CREATE TABLE revision(
    pair TEXT NOT NULL, version INTEGER NOT NULL, edges TEXT NOT NULL,
    note TEXT NOT NULL, changed_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(pair, version))"""


def check_store(db, create):
    store_id = db.execute("PRAGMA application_id").fetchone()[0]
    if store_id == STORE_ID:
        return
    if create and store_id == 0 and not db.execute(
        "SELECT 1 FROM sqlite_master LIMIT 1"
    ).fetchone():
        db.execute(CREATE_HISTORY)
        db.execute(f"PRAGMA application_id={STORE_ID}")
        return
    raise ValueError("所选文件不是本工具的词边修订库")


def review_key(model_id, result):
    return digest([model_id, result["source"], result["target"]])


def revisions(path, key):
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        check_store(db, False)
        rows = db.execute("SELECT version, edges, note, changed_utc FROM revision "
                          "WHERE pair=? ORDER BY version", (key,))
        return [{"version": v, "edges": json.loads(e), "note": n, "utc": d}
                for v, e, n, d in rows]


def revise(path, key, base, edges, note):
    if not note.strip():
        raise ValueError("请填写修订理由")
    with closing(sqlite3.connect(path, timeout=5)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        check_store(db, True)
        current = db.execute("SELECT COALESCE(MAX(version),0) FROM revision WHERE pair=?",
                             (key,)).fetchone()[0]
        if current != base:
            raise ValueError(f"修订版本已变更：当前 {current}，提交依据 {base}；请先重开查看")
        db.execute("INSERT INTO revision(pair,version,edges,note) VALUES(?,?,?,?)",
                   (key, base + 1, json.dumps(sorted(edges)), note))
    return base + 1
