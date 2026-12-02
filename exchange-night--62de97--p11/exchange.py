"""Exchange Night: a deterministic, turn-based telephone exchange."""
import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import random
import shlex
import tempfile

LINES = {"A": "码头铜线", "B": "山脊载波", "C": "邮局备线"}
END = 12


@dataclass(frozen=True)
class Call:
    code: str
    name: str
    arrival: int
    due: int
    routes: tuple
    value: int
    parent: str
    message: str
    receipt: str


SCRIPTS = {
    "ferry": (
        ("潮灯雾夜", "海雾吞了外港的三盏红灯。凌晨换班前，只有你还守着总机。"),
        ("灯船测深", "灯船：礁标在左舷，再给我们一个潮尺数。", "水深报交引航员。他换了一条进港路。"),
        ("船员晚信", "水手：替我告诉她，今晚的栀子花算我种的。", "窗里响起笑声，晚信到了。"),
        ("排字房", "主编：潮汐公报在等标题，轮转机还热着。", "报头赶在落版前印好。"),
        ("渡口钥匙", "门房：找到了旧渡口的钥匙，请车站派人。", "接应员摸到钥匙，推开了进站的铁门。"),
        ("病房问候", "护士：门口有一封写给六床的明信片。", "病人听到远方寄来的那句问候。"),
        ("引航转令", "引航员：灯船的数字正好，通知拖船接缆。", "拖船挂上缆绳，开始缓慢进港。"),
        ("末班接驳", "站长：钥匙到了。请售票员先别锁窗。", "末班客人赶上了渡轮。"),
        ("港灯回执", "水手长：拖船靠近了，叫醒守灯人。", "三盏红灯逐一亮起，港口重新有了轮廓。"),
        ("早餐订货", "食堂：最后一篮面包送到哪一班？", "值早班的人领到热面包。"),
    ),
    "snow": (
        ("雪线邮路", "厚雪截断山口。今夜，电线里的话比邮车走得更远。"),
        ("坡顶雪尺", "护路员：西坡有新积雪，我得把刻度报下去。", "测量值送到清雪班，领班摊开地图。"),
        ("家书回音", "学生：可以给留校的姐姐说一句新年好吗？", "姐姐答应把门口的雪人留到明早。"),
        ("礼堂布幕", "场务：礼堂的蓝布够不够遮住后窗？", "窗帘拉好，排练继续。"),
        ("邮车轮链", "车手：轮链刚到仓，请转告车库。", "车库备好工具，装上了链条。"),
        ("手套失物", "票房：有人把一双羊毛手套落在长椅上。", "手套回到一位售票员的手上。"),
        ("清雪回报", "领班：有刻度就能出车，通知山腰岗。", "清雪车过了第一个弯。"),
        ("山腰交袋", "邮递员：车库可以发车，让中继站等一等。", "两只邮袋在山腰完成交接。"),
        ("山口放行", "山腰岗：路肩清出来了，给山口一个信号。", "晨光到来前，雪线中央有了第一道车辙。"),
        ("暖炉添煤", "锅炉房：哪间屋子的火要灭了？", "最后一筐炭送进候车室。"),
    ),
}
# Release tick, absolute deadline, alternative (trunk, transit ticks), points, prerequisite
PLAN = (
    (0, 5, (("A",3),("C",4)), 2, ""),
    (0, 3, (("A",2),("B",3)), 2, ""),
    (1, 5, (("B",2),("C",3)), 2, ""),
    (1, 6, (("A",2),("C",3)), 2, ""),
    (3, 7, (("B",2),("C",2)), 2, ""),
    (0, 8, (("B",3),("C",2)), 3, "1"),
    (0, 10, (("A",3),("B",2)), 3, "4"),
    (0, 11, (("A",3),("B",2)), 4, "6"),
    (7, 12, (("C",3),("B",2)), 2, ""),
)


class Shift:
    def __init__(self, story, seed):
        rng = random.Random(seed)
        self.story, self.seed = story, seed
        self.clock = 0
        self.calls = {}
        for i, ((arrival,due,routes,value,parent),(name,msg,receipt)) in enumerate(zip(PLAN,SCRIPTS[story][1:]), 1):
            # External callers vary by one tick. Initial choices and continuations are stable.
            if arrival:
                arrival += rng.randrange(2)
            self.calls[str(i)] = Call(str(i),name,arrival,due,routes,value,parent,msg,receipt)
        # A scheduled line test is printed in advance. Reservations may end at its start.
        self.test_line = rng.choice(tuple(LINES))
        self.test_start = rng.randrange(2, 7)
        self.test_end = self.test_start + 3
        self.done = set()
        self.busy = {}
        self.actions = []
        self.journal = []
        self.settle()

    def settled(self, call):
        return call.code in self.done or any(code == call.code for code, _ in self.busy.values())

    def available(self, call):
        return (not self.settled(call) and call.arrival <= self.clock < call.due
                and (not call.parent or call.parent in self.done))

    def obstruction(self, call, line, length):
        end = self.clock + length
        reasons = []
        if line in self.busy:
            reasons.append(f"占用至 :{self.busy[line][1]:02d}")
        if line == self.test_line and self.clock < self.test_end and self.test_start < end:
            reasons.append(f"与 :{self.test_start:02d}–:{self.test_end:02d} 检修冲突")
        if end > call.due:
            reasons.append(f"到达 :{end:02d} 已过期限")
        return "、".join(reasons)

    def choices(self):
        for call in self.calls.values():
            if self.available(call):
                for line, length in call.routes:
                    if not self.obstruction(call, line, length):
                        yield (call.code, line)

    def settle(self):
        for line, (code, end) in list(self.busy.items()):
            if end == self.clock:
                self.done.add(code)
                del self.busy[line]
                self.log("已送达 " + self.calls[code].name + " · " + self.calls[code].receipt)
        for call in self.calls.values():
            if call.due == self.clock and not self.settled(call) and (not call.parent or call.parent in self.done):
                self.log("超时 " + call.name)

    def log(self, text):
        self.journal.append(f"02:{self.clock:02d}  {text}")

    def step(self, action):
        if self.clock >= END:
            raise ValueError("本班已结束。")
        if action != "wait":
            parts = action.split("/")
            if tuple(parts) not in self.choices():
                raise ValueError("无法接入：检查来电号、空闲线路及送达期限。")
            code, line = parts
            call = self.calls[code]
            end = self.clock + dict(call.routes)[line]
            self.busy[line] = code, end
            self.log(f"接入 {code} {call.name} → {line}，02:{end:02d} 到达")
        else:
            self.log("值守一分钟")
        self.actions.append(action)
        self.clock += 1
        self.settle()

    @property
    def score(self):
        return sum(self.calls[k].value for k in self.done)

    def board(self):
        rows = [f"02:{self.clock:02d}  {SCRIPTS[self.story][0][0]}  ·  {self.score} 分"]
        rows.append(f"线路检修预告：{self.test_line} 在 :{self.test_start:02d}–:{self.test_end:02d} 停接，结束时刻即恢复。")
        for line, name in LINES.items():
            active = self.busy.get(line)
            rows.append(f"  {line} {name}　" + (f"{self.calls[active[0]].name} → 02:{active[1]:02d}" if active else "检修" if line == self.test_line and self.test_start <= self.clock < self.test_end else "空闲"))
        if self.clock == END:
            rows.append(self.ending())
            return "\n".join(rows)
        for call in self.calls.values():
            if self.available(call):
                options = []
                for line, duration in call.routes:
                    reason = self.obstruction(call, line, duration)
                    label = f"{line} 占线 {duration} 分钟"
                    options.append(f"{label}（{reason}）" if reason else label)
                opts = " / ".join(options)
                onward = [c.name for c in self.calls.values() if c.parent==call.code]
                rows.append(f"[{call.code}] {call.message}  截止 :{call.due:02d}，{opts}；送达得 {call.value} 分"
                            + (f"，送达后转来 {'、'.join(onward)}" if onward else ""))
        rows.append("可接 " + ("  ".join(f"{c}/{l}" for c,l in self.choices()) or "暂无，等待下一分钟"))
        return "\n".join(rows)

    def ending(self):
        return (f"交班 · {len(self.done)}/9 封已送达，{self.score}/22 分。\n"
                + ("主干回执在桌上。" if "8" in self.done else "主干回执没有赶到。")
                + (" 中继交接成功。" if "7" in self.done else " 中继交接留给了早班。")
                + " 城镇里的小事送达 " + str(len(self.done & {"2","3","5","9"})) + "/4。")


def policy(game, style):
    moves = list(game.choices())
    if not moves:
        return "wait"
    def priority(move):
        c, line = move
        job = game.calls[c]
        duration = dict(job.routes)[line]
        if style == "relay":
            return (c not in {"1","4","6","7","8"}, job.due, duration, c, line)
        return (job.due, duration, c, line)
    return "/".join(min(moves,key=priority))


def comparison(game, minute, replacement):
    """Change one decision, retain later recorded actions when legal, otherwise wait."""
    if game.clock != END:
        raise ValueError("交班后可复盘；请先完成整班。")
    if not 0 <= minute < END:
        raise ValueError("分钟须为 0 到 11。")
    alternate = Shift(game.story, game.seed)
    substitutions = []
    for tick, action in enumerate(game.actions):
        if tick == minute:
            action = replacement
        elif tick > minute and action != "wait" and tuple(action.split("/")) not in alternate.choices():
            substitutions.append((tick, action))
            action = "wait"
        alternate.step(action)
    def labels(codes):
        return "、".join(f"{c} {game.calls[c].name}" for c in sorted(codes)) or "无"
    lines = [f"反事实复盘 · 02:{minute:02d} 将 {game.actions[minute]} 改成 {replacement}",
             "后续保留原操作，因分流失效的接线改成等待；两种班表及来话种子相同。",
             f"总分 {game.score} → {alternate.score}；新增送达：{labels(alternate.done-game.done)}",
             f"失去送达：{labels(game.done-alternate.done)}",
             "被迫等待：" + ("、".join(f":{tick:02d} {action}" for tick, action in substitutions) or "无"),
             "可重演操作：" + " ".join(alternate.actions), "对照交班簿", *alternate.journal]
    return "\n".join(lines)


def save(game, path):
    doc = dict(format=1,story=game.story,seed=game.seed,actions=game.actions)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w",dir=path.parent,delete=False,encoding="utf8") as f:
            temporary = f.name
            json.dump(doc,f)
        os.replace(temporary,path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def load(path):
    obj = json.loads(path.read_text())
    if not isinstance(obj,dict) or type(obj.get("format")) is not int or obj["format"]!=1 or obj.get("story") not in tuple(SCRIPTS) or type(obj.get("seed")) is not int:
        raise ValueError("无法识别此班表存档。")
    actions = obj.get("actions")
    if not isinstance(actions,list) or len(actions)>END or any(not isinstance(a,str) for a in actions):
        raise ValueError("存档行动不完整。")
    game = Shift(obj["story"],obj["seed"])
    for act in actions:
        game.step(act)
    return game


def main():
    ap = argparse.ArgumentParser(description="夜间接线员 · 单人终端调度游戏")
    ap.add_argument("--story",choices=SCRIPTS,default="ferry")
    ap.add_argument("--seed",type=int,default=7)
    ap.add_argument("--load",type=Path)
    ap.add_argument("--demo",choices=["relay","deadline"])
    ap.add_argument("--compare", nargs=2, metavar=("MINUTE", "ACTION"),
                    help="复演已完成的 --load 存档或 --demo 班次，改变指定分钟的操作")
    a = ap.parse_args()
    if a.compare and not (a.load or a.demo):
        ap.error("--compare 需要已完成的 --load 存档或 --demo 班次")
    try:
        g = load(a.load) if a.load else Shift(a.story,a.seed)
    except (ValueError,OSError) as e:
        ap.exit(2,f"读档失败：{e}\n")
    if a.compare and not a.demo and g.clock != END:
        ap.error("请提供已完成的班次存档")
    print(SCRIPTS[g.story][0][1])
    print("输入 来电号/线路 接线（如 1/A），wait 值守一分钟，log 查交班簿，save 路径 保存，quit 离开。")
    print(g.board())
    while g.clock < END:
        try:
            text = policy(g,a.demo) if a.demo else input("总机> ").strip()
        except EOFError:
            return
        if a.demo:
            print("总机>",text)
        try:
            words = shlex.split(text)
            if len(words)==2 and words[0]=="save":
                save(g,Path(words[1]));print("已存档。");continue
            if text == "log":
                print("\n".join(g.journal) or "刚交班。");continue
            if text == "quit":
                return
            start = len(g.journal)
            g.step(text.upper() if "/" in text else text)
            print("\n".join(g.journal[start:]))
            print(g.board())
        except (ValueError,OSError) as e:
            print("未推进：",e)
    print("交班簿\n"+"\n".join(g.journal))
    if a.compare:
        try:
            action = a.compare[1].upper() if "/" in a.compare[1] else a.compare[1]
            print(comparison(g, int(a.compare[0]), action))
        except ValueError as exc:
            ap.exit(2, f"复盘失败：{exc}\n")
        return
    if a.demo:
        return
    print("交班后可输入 compare 分钟 来电号/线路（或 wait），save 路径 保存，quit 离开。")
    while True:
        try:
            words = shlex.split(input("交班> ").strip())
            if words == ["quit"]:
                return
            if len(words) == 2 and words[0] == "save":
                save(g, Path(words[1]))
                print("已存档。")
            elif len(words) == 3 and words[0] == "compare":
                action = words[2].upper() if "/" in words[2] else words[2]
                print(comparison(g, int(words[1]), action))
            else:
                print("使用 compare 分钟 操作、save 路径或 quit。")
        except EOFError:
            return
        except (ValueError, OSError) as exc:
            print("复盘或保存失败：", exc)


if __name__ == "__main__":
    main()
