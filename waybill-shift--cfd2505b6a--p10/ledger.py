"""Local single-train ledger. All mutations share one SQLite transaction."""
import copy
import json
import sqlite3
from pathlib import Path

from handoff import make_receipt


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_layout(spec):
    def positive(value):
        return type(value) is int and 0 < value < 10**8

    def label(value):
        return isinstance(value, str) and bool(value.strip()) and len(value) <= 100

    try:
        spec = copy.deepcopy(spec)
        stations, tracks, cars = spec["stations"], spec["tracks"], spec["cars"]
        require(isinstance(stations, list) and 2 <= len(stations) <= 100 and all(map(label, stations))
                and len(stations) == len(set(stations)), "站序需含 2–100 个不同站名")
        require(label(spec["name"]) and label(spec["train"]) and positive(spec["limit"]) and spec["at"] in stations, "线路名、车次、起站或列长上限无效")
        require(isinstance(tracks, dict) and bool(tracks), "请提供股道")
        for name, track in tracks.items():
            require(label(name) and track["station"] in stations and positive(track["capacity"]) and
                    isinstance(track["types"], list) and track["types"] and all(map(label, track["types"])), "股道设置无效")
        require(isinstance(cars, list), "车册必须为数组")
        ids = set()
        for car in cars:
            cid = car["id"]
            require(label(cid) and cid not in ids, "车辆标记须唯一且非空")
            ids.add(cid)
            car["owner"] = car.get("owner", cid.split()[0])
            require(label(car["owner"]), f"{cid} 业主无效")
            require(label(car["type"]) and positive(car["length"]) and car["track"] in tracks, f"{cid} 车型、长度或起始股道无效")
            require(car["type"] in tracks[car["track"]]["types"], f"{cid} 起始股道不接收该车型")
            require(type(car["face"]) is int and 1 <= car["face"] <= 4 and isinstance(car["bills"], list) and len(car["bills"]) == 4, f"{cid} 需要四面运单及有效面号")
            for bill in car["bills"]:
                require(isinstance(bill, list) and len(bill) == 3 and bill[0] in tracks and label(bill[1]) and
                        type(bill[2]) is int and 0 <= bill[2] < 1000, f"{cid} 目的股道、货物或停班数无效")
            ready = car.get("ready", 1)
            require(positive(ready), f"{cid} 可取班号无效")
            car["ready"] = ready
        for name, track in tracks.items():
            require(sum(c["length"] for c in cars if c["track"] == name) <= track["capacity"], f"{name} 初始车辆超长")
        return dict(layout=spec, shift=0, run=None, archive=[])
    except (TypeError, AttributeError, KeyError, IndexError) as exc:
        raise ValueError(f"车册字段缺失或格式错误，{exc}") from exc


def current_bill(car):
    return car["bills"][car["face"] - 1]


def direction_for(layout):
    return -1 if layout["at"] == layout["stations"][-1] else 1


def prepare(state, direction):
    lay = state["layout"]
    require(type(direction) is int and direction in (-1, 1), "方向无效")
    steps = lay["stations"][::direction]
    route = steps[steps.index(lay["at"]):]
    require(len(route) >= 2, "此方向已经到达线路尽头")
    tracks, cars = lay["tracks"], lay["cars"]
    positions = {c["id"]: c["track"] for c in cars}
    jobs, refused, lengths = [], [], []
    run_no = state["shift"] + 1
    used = {t: sum(c["length"] for c in cars if c["track"] == t) for t in tracks}
    aboard = sum(c["length"] for c in cars if c["track"] is None)
    moved = set()
    for i, stop in enumerate(route):
        for car in cars:
            cid = car["id"]
            dest, cargo, _ = current_bill(car)
            if positions[cid] is not None or tracks[dest]["station"] != stop:
                continue
            if used[dest] + car["length"] > tracks[dest]["capacity"] or car["type"] not in tracks[dest]["types"]:
                refused.append([stop, cid, "到站股道不接收或余长不足，留在列上"])
                continue
            jobs.append([i, "drop", cid, dest, cargo, car["face"]])
            positions[cid] = dest
            used[dest] += car["length"]
            aboard -= car["length"]
            moved.add(cid)
        for car in cars:
            cid = car["id"]
            origin = positions[cid]
            if origin is None or tracks[origin]["station"] != stop or cid in moved:
                continue
            dest, cargo, _ = current_bill(car)
            dest_station = tracks[dest]["station"]
            reserved = sum(c["length"] for c in cars if positions[c["id"]] is None and current_bill(c)[0] == dest)
            if car["ready"] > run_no:
                reason = f"装卸留置，班 {car['ready']} 起可取"
            elif dest_station not in route[i+1:]:
                reason = "目的站不在本班前方"
            elif car["type"] not in tracks[dest]["types"]:
                reason = f"{dest} 不接收{car['type']}"
            elif used[dest] + reserved + car["length"] > tracks[dest]["capacity"]:
                reason = f"{dest} 可分配 {tracks[dest]['capacity'] - used[dest] - reserved} 尺，需 {car['length']} 尺"
            elif aboard + car["length"] > lay["limit"]:
                reason = f"列车余长 {lay['limit'] - aboard} 尺，需 {car['length']} 尺"
            else:
                jobs.append([i, "pick", cid, origin, cargo, car["face"]])
                positions[cid] = None
                aboard += car["length"]
                used[origin] -= car["length"]
                moved.add(cid)
                continue
            refused.append([stop, cid, reason])
        lengths.append(aboard)
    for car in cars:
        if car["track"] is None and tracks[current_bill(car)[0]]["station"] not in route:
            refused.append([route[0], car["id"], "在途续挂，目的站不在本班线路内"])
    return dict(no=run_no, direction=direction, route=route, cursor=0, jobs=jobs,
                refused=refused, lengths=lengths, receipts=[], closed=False)


def apply(state, op, no, cursor, cid="", direction=1):
    lay, run = state["layout"], state["run"]
    if op == "open":
        require(no == state["shift"] + 1 and (run is None or run["closed"]), "班号已使用或上一班尚未交班")
        state["run"] = prepare(state, direction)
        state["shift"] = no
        return "已开班，分站清单已生成"
    require(run and no == run["no"] and not run["closed"], "此班已结束或班号有误")
    require(cursor == run["cursor"], "列车位置已改变，请刷新")
    cars = {c["id"]: c for c in lay["cars"]}
    if op in ("pick", "drop"):
        job = next((j for j in run["jobs"] if j[:3] == [cursor, op, cid]), None)
        require(job, "该车无此站作业")
        car, track = cars[cid], job[3]
        require(not any(r[:3] == job[:3] for r in run["receipts"]), "该动作已登记")
        if op == "pick":
            require(car["track"] == track, "车辆实际位置不在取车股道")
            used = sum(c["length"] for c in cars.values() if c["track"] is None)
            require(used + car["length"] <= lay["limit"], "实际列长不足，先登记送达或留车待班")
            car["track"] = None
        else:
            require(car["track"] is None, "尚未登记取车，无法交付")
            used = sum(c["length"] for c in cars.values() if c["track"] == track)
            require(used + car["length"] <= lay["tracks"][track]["capacity"], "实际股道余长不足")
            car["track"] = track
        run["receipts"].append(job)
        return "已登记取车" if op == "pick" else "交付回执已登记，结班时翻面"
    if op == "next":
        require(cursor + 1 < len(run["route"]), "已经到达终点")
        run["cursor"] += 1
        lay["at"] = run["route"][run["cursor"]]
        return "已登记抵达 " + lay["at"]
    require(op == "close", "未知操作")
    for _, action, cid, *_ in run["receipts"]:
        if action == "drop":
            car = cars[cid]
            car["ready"] = no + 1 + current_bill(car)[2]
            car["face"] = car["face"] % 4 + 1
    run["closed"] = True
    state["archive"].append(copy.deepcopy(run))
    return "交班已保存，已送达车辆各翻一面"


class Ledger:
    def __init__(self, path, layout_path):
        self.path = str(path)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY, data TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS events(token TEXT PRIMARY KEY, payload TEXT, result TEXT)")
            if db.execute("SELECT id FROM ledger").fetchone() is None:
                state = load_layout(json.loads(Path(layout_path).read_text(encoding="utf-8")))
                db.execute("INSERT INTO ledger VALUES(1,?)", (json.dumps(state, ensure_ascii=False),))

            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='handoffs'").fetchone():
                db.execute("CREATE TABLE handoffs(shift INTEGER PRIMARY KEY, record TEXT NOT NULL)")
                stored = json.loads(db.execute("SELECT data FROM ledger WHERE id=1").fetchone()[0])
                for run in stored["archive"]:
                    self._store_handoff(db, make_receipt(run))

    @staticmethod
    def _store_handoff(db, receipt):
        db.execute("INSERT INTO handoffs VALUES(?,?)",
                   (receipt["shift"], json.dumps(receipt, ensure_ascii=False)))

    def handoff(self, shift):
        with self.connect() as db:
            row = db.execute("SELECT record FROM handoffs WHERE shift=?", (shift,)).fetchone()
        require(row, "该班尚无交班收据")
        return json.loads(row[0])

    def connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def state(self):
        with self.connect() as db:
            return json.loads(db.execute("SELECT data FROM ledger WHERE id=1").fetchone()[0])

    def event(self, token, op, no, cursor, cid="", direction=1):
        require(isinstance(token, str) and 1 <= len(token) <= 512, "回执号无效")
        payload = json.dumps([op, no, cursor, cid, direction], ensure_ascii=False)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT payload,result FROM events WHERE token=?", (token,)).fetchone()
            if prior:
                require(prior[0] == payload, "同一回执号的内容不同")
                return prior[1] + "（已登记）"
            state = json.loads(db.execute("SELECT data FROM ledger WHERE id=1").fetchone()[0])
            message = apply(state, op, no, cursor, cid, direction)
            if op == "close":
                self._store_handoff(db, make_receipt(state["run"], state["layout"]))
            db.execute("UPDATE ledger SET data=? WHERE id=1", (json.dumps(state, ensure_ascii=False),))
            db.execute("INSERT INTO events VALUES(?,?,?)", (token, payload, message))
            return message
