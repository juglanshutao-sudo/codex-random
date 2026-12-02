"""Eight hand-authored places and their original documents. Coordinates are x, y."""
from copy import deepcopy
import hashlib
import json


class Plan:
    def __init__(self, width, height):
        self.cells = [["#" if x in (0, width-1) or y in (0, height-1) else "."
                       for x in range(width)] for y in range(height)]

    def rect(self, x1, y1, x2, y2, char):
        for y in range(y1, y2+1):
            for x in range(x1, x2+1):
                self.cells[y][x] = char
        return self

    def wall(self, x1, y1, x2, y2, gaps=()):
        self.rect(x1, y1, x2, y2, "#")
        for x, y in gaps:
            self.cells[y][x] = "."
        return self

    def finish(self):
        return ["".join(row) for row in self.cells]


def door(x, y, ident, **kw):
    return dict(pos=[x, y], id=ident, open=False, jam=0, locked=False, **kw)


def lamp(x, y, radius=6, group=None):
    return dict(pos=[x, y], radius=radius, group=group or f"lamp-{x}-{y}", covered=False)


def obj(ident, name, x, y, main=True, weight=0, text="", reward=1):
    return dict(id=ident, name=name, pos=[x, y], main=main, weight=weight,
                text=text, reward=reward, carried=False)


def guard(ident, route, facing="e", pace=2):
    return dict(id=ident, pos=list(route[0]), patrol=[list(p) for p in route], facing=facing, pace=pace)


def console(ident, name, x, y, effect, cost=4, **kw):
    return dict(id=ident, name=name, pos=[x, y], effect=effect, cost=cost, **kw)


def base(number, title, subtitle, plan, start, **kw):
    result = dict(id=number, title=title, subtitle=subtitle, grid=plan.finish(), start=list(start),
                  doors=[], lights=[], guards=[], objects=[], consoles=[], circuits={"house": True},
                  required=1, exits=[dict(pos=list(start), name="entry 入口")], deadline=None,
                  requires=[], brief="", hint="", ending="")
    result.update(kw)
    for light in result["lights"]:
        result["circuits"].setdefault(light["group"], True)
    return result


def build_catalog():
    missions = []
    p = Plan(21, 11).rect(1, 5, 9, 9, ",").wall(10, 1, 10, 9, [(10, 6)])
    p.wall(3, 3, 8, 3, [(5, 3)]).rect(11, 7, 18, 9, ",")
    missions.append(base(0, "最后一课", "THE QUIET ANNEX", p, (2, 8),
        doors=[door(10, 6, "annex")], lights=[lamp(7, 6, 5), lamp(16, 2, 4)],
        guards=[guard("A", [(16, 4), (18, 4), (18, 2), (13, 2), (13, 4)])],
        objects=[obj("lesson", "练习档案", 13, 8, text="老同事留下最后一条注释：走出一扇门，也要记得关上它。"),
                 obj("postcard", "未寄出的明信片", 18, 2, False, text="‘这不是废纸。上面还有人。’")],
        brief="馆长带走了钥匙，老同事留给你一张地毯路线。先从无人值守的附楼学会进出。",
        hint="你在 (2,8)。沿地毯走到灯 (7,6) 旁，用 use lamp0 关灯；到门 (10,6) 旁 peek e，再 use annex。取回 X (13,8)，回入口 E 输入 extract。o 是自选挑战。",
        ending="你带回练习档案。真正的清空名单还在主楼。"))

    p = Plan(29, 15).wall(14, 1, 14, 13, [(14, 3), (14, 11)])
    p.wall(1, 7, 12, 7, [(6, 7)]).wall(19, 6, 19, 12, [(19, 9)])
    p.rect(1, 10, 13, 13, ",").rect(15, 10, 18, 13, ",").rect(20, 9, 27, 13, ",")
    p.rect(3, 3, 13, 3, "=").rect(15, 3, 27, 3, "=").wall(8, 2, 9, 5)
    missions.append(base(1, "借阅清单", "NAMES BEHIND NUMBERS", p, (2, 12), requires=[0],
        doors=[door(14, 3, "upper"), door(14, 11, "lower")],
        lights=[lamp(11, 3, 7), lamp(23, 4, 6), lamp(21, 12, 4)],
        guards=[guard("A", [(20, 3), (26, 3), (26, 6), (20, 6)]),
                guard("B", [(10, 8), (10, 11), (5, 11), (5, 8)], "s")],
        objects=[obj("register", "借阅总册", 25, 2, text="读者编号旁边还有手写的名字。清空程序只认编号。"),
                 obj("names", "夜校读者名单", 24, 11, False, text="夜校老师愿意替这些名字作证。公共支持 +1。")],
        brief="总册在亮着灯的北厅。地毯绕得远，金属引道却把每一步传向守卫。夜校名单是可放弃的第二份证据。",
        hint="北门是短路，南门是静路。灯可以关，门可以再关；走到图标旁用 inspect x y 查 ID。",
        ending="总册证明有人使用过这些书。清空协议的数字第一次有了名字。"))

    p = Plan(31, 15).rect(1, 5, 29, 8, "=").rect(1, 1, 29, 3, ",")
    p.wall(1, 4, 29, 4, [(6, 4), (15, 4), (24, 4)]).wall(10, 1, 10, 3).wall(20, 1, 20, 3)
    p.rect(1, 10, 29, 13, ",").wall(4, 10, 7, 11).wall(22, 10, 25, 11)
    missions.append(base(2, "回声库房", "TWO OF THREE", p, (2, 12), requires=[1], required=2,
        doors=[door(6, 4, "west"), door(15, 4, "center"), door(24, 4, "east")],
        lights=[lamp(15, 7, 8), lamp(5, 2, 3), lamp(26, 2, 3)],
        guards=[guard("A", [(10, 6), (22, 6), (22, 9), (10, 9)]), guard("B", [(3, 2), (8, 2)], pace=3)],
        objects=[obj("west", "西柜·交接件", 4, 2, text="西柜留有一名保管员的签字。"),
                 obj("center", "中柜·时间件", 15, 2, text="两份记录时间不同，却指向同一辆清运车。"),
                 obj("east", "东柜·运输件", 26, 2, text="运输栏的目的地从未公开。"),
                 obj("carbon", "复写纸里的地址", 15, 12, False, text="被压在纸下的地址通往另一个小阅览室。")],
        brief="三间柜房只需带回两份记录；第三份也能增加公共支持。门外的金属走廊把声音传得很远。",
        hint="先决定两间柜房，或冒险取第三份。门能隔声；关灯只能改变视线，不能抹掉脚步。",
        ending="两份记录彼此作证。‘例行清运’开始显出另一个用途。"))

    p = Plan(29, 15).wall(13, 1, 13, 13, [(13, 5), (13, 11)])
    p.wall(17, 7, 27, 7, [(20, 7), (25, 7)]).rect(1, 9, 12, 13, ",").rect(14, 9, 27, 13, ",")
    p.rect(2, 2, 6, 2, ",").wall(18, 3, 21, 3)
    powered = door(13, 5, "powered", power="grid")
    missions.append(base(3, "临时停电", "POWER DEBT", p, (2, 12), requires=[1], circuits={"grid": True},
        doors=[powered, door(13, 11, "service")],
        lights=[lamp(8, 5, 7, "grid"), lamp(19, 5, 6, "grid"), lamp(24, 11, 6, "grid")],
        consoles=[console("grid-west", "西侧总开关", 6, 11, "toggle", 1, group="grid"),
                  console("grid-east", "东侧总开关", 24, 8, "toggle", 1, group="grid"),
                  console("service-release", "旧梯安全销", 4, 2, "flag", 5, flag="service")],
        guards=[guard("A", [(22, 2), (26, 2), (26, 6), (22, 6)], "s"),
                guard("B", [(8, 4), (11, 4), (11, 7), (8, 7)])],
        objects=[obj("minutes", "停电会议记录", 23, 12, text="停电不是故障，而是删去记录时使用的空白。"),
                 obj("receipt", "维修员留条", 23, 3, False, text="维修员写道：旧梯还能用，只是没人愿意签字。")],
        exits=[dict(pos=[26, 2], name="electric shutter 电动卷门", power="grid"),
               dict(pos=[2, 12], name="old stair 旧梯", flag="service")],
        brief="总开关同时控制照明、北侧卷门和电动出口。停电换来黑暗，也会改变返程条件。",
        hint="东西两个 K 控制同一电路。南侧普通门不需电；西北旧梯安全销可预备另一条撤离路。入口始终可以 retreat 放弃任务。",
        ending="记录里出现了一次被人为安排的停电。维修员不是唯一知情者。"))

    p = Plan(31, 17).wall(10, 1, 10, 15, [(10, 4), (10, 12)]).wall(20, 1, 20, 15, [(20, 6), (20, 12)])
    p.wall(1, 8, 29, 8, [(5, 8), (15, 8), (25, 8)]).rect(1, 10, 9, 15, ",")
    p.rect(11, 10, 19, 15, ",").rect(21, 10, 29, 15, ",").rect(3, 2, 7, 2, ",").wall(24, 4, 27, 4)
    missions.append(base(4, "两人夜班", "A REPORT IS NOT A PERSON", p, (2, 14), requires=[2, 3], required=2,
        doors=[door(10, 4, "west-n"), door(10, 12, "west-s"), door(20, 6, "east-n"), door(20, 12, "east-s")],
        lights=[lamp(15, 5, 6), lamp(25, 3, 5), lamp(25, 13, 5)],
        guards=[guard("A", [(12, 4), (18, 4), (18, 7), (12, 7)]),
                guard("B", [(21, 5), (23, 5), (23, 7), (21, 7)])],
        objects=[obj("shift", "甲班交班纸", 27, 2, text="第一张交班纸只写‘无事’。背面是另一个人的求助。"),
                 obj("reply", "乙班回执", 15, 14, text="回执写着：收到，先别让任何人被开除。"),
                 obj("letter", "值夜人的家信", 4, 3, False, text="这些守卫也只是等着下班的人。")],
        brief="东侧交接通道让两名夜班守卫能够互相通报。报告者去查旧位置，接报者两拍后守外围；8 拍后扩大外围，旧线索最终失效。",
        hint="两张交班纸缺一不可。绕行路线连成环；一枚硬币未必能把两人都引走。门墙会吸收喊声，intel 只记录实际听到的分工。",
        ending="交班纸证明守卫只是照章工作。你保留了他们没有说出口的话。"))

    p = Plan(31, 15).wall(5, 4, 25, 4, [(10, 4), (20, 4)]).wall(15, 5, 15, 13, [(15, 8), (15, 12)])
    p.rect(1, 11, 14, 12, "=").rect(16, 11, 29, 12, "=").rect(1, 1, 4, 10, ",").rect(26, 1, 29, 10, ",")
    p.wall(7, 6, 10, 8).wall(20, 8, 24, 9)
    missions.append(base(5, "最后一班车", "THE DEPARTURE WINDOW", p, (2, 12), requires=[4], deadline=180,
        doors=[door(15, 8, "middle"), door(15, 12, "loading")],
        lights=[lamp(11, 12, 6), lamp(24, 12, 6), lamp(19, 3, 5)],
        guards=[guard("A", [(7, 10), (13, 10), (13, 13), (7, 13)], pace=3),
                guard("B", [(18, 2), (24, 2), (24, 3), (18, 3)])],
        consoles=[console("emergency", "货梯机械解锁", 3, 2, "flag", 8, flag="emergency")],
        objects=[obj("film", "清运现场底片", 18, 7, text="底片的最后一格拍到了车厢里还没拆掉的馆藏标牌。"),
                 obj("voice", "司机录音", 27, 2, False, text="司机说他以为箱子里都是旧家具。")],
        exits=[dict(pos=[28, 12], name="delivery van 接应车", opens=70, closes=180),
               dict(pos=[2, 12], name="freight lift 货梯", flag="emergency")],
        brief="接应车只在第 70 至 179 拍停靠。取走底片就赶车，或者先花时间解开旧货梯，把期限变成一次取舍。",
        hint="extract 本身需一拍，必须在 180 前完成。西北 K (3,2) 的机械解锁需 8 拍；解锁后车走了也能从货梯撤离。",
        ending="底片赶在清运之前离开了建筑。有些事情终于无法只用文字否认。"))

    p = Plan(31, 17).wall(8, 1, 8, 15, [(8, 4), (8, 13)]).rect(8, 13, 8, 13, "v")
    p.wall(20, 7, 20, 14, [(20, 10)]).rect(1, 10, 7, 15, ",").rect(9, 11, 19, 15, ",")
    p.rect(21, 11, 29, 15, ",").wall(12, 8, 16, 9).rect(10, 2, 18, 2, "=")
    return_door = door(8, 4, "return", flag="return")
    return_door["locked"] = True
    missions.append(base(6, "沉重的证词", "PREPARE THE RETURN", p, (2, 13), requires=[4],
        doors=[return_door, door(20, 10, "ledger")], lights=[lamp(14, 4, 6), lamp(25, 9, 7)],
        guards=[guard("A", [(24, 6), (28, 6), (28, 10), (24, 10)]),
                guard("B", [(12, 3), (17, 3), (17, 6), (12, 6)], pace=3)],
        consoles=[console("return-release", "北侧检修门释放", 26, 3, "flag", 4, flag="return")],
        objects=[obj("ledger", "铅封账本", 24, 12, weight=3, text="沉重的不是铅封，而是从未公布的那一栏支出。"),
                 obj("plates", "备用印版", 28, 3, False, weight=2, text="印版足够重，却能让任何人重印原始记录。")],
        brief="去时能钻过的通风道，抱着账本便过不去。重物会拖慢每一步，并放大脚步声；返程必须先准备。",
        hint="先找北侧检修门释放 K (26,3)。重量 3 起不能进入 v；重量 3/5 起每步多 1/2 拍及噪声。drop 可暂放，之后还能 take。",
        ending="你抱着账本走出了检修门。纸张的分量第一次成为可以核对的数字。"))

    p = Plan(33, 17).wall(11, 1, 11, 15, [(11, 4), (11, 12)]).wall(22, 1, 22, 15, [(22, 5), (22, 12)])
    p.wall(1, 8, 31, 8, [(6, 8), (17, 8), (28, 8)]).rect(1, 10, 10, 15, ",")
    p.rect(12, 10, 21, 15, ",").rect(23, 10, 31, 15, ",").wall(3, 5, 8, 5).wall(25, 9, 26, 11)
    missions.append(base(7, "永不清空", "NOTHING ERASED", p, (2, 14), requires=[5, 6], required=0,
        required_flag="broadcast", circuits={"archive": True},
        doors=[door(11, 4, "west-n"), door(11, 12, "west-s"), door(22, 5, "east-n"), door(22, 12, "east-s")],
        lights=[lamp(6, 3, 5, "archive"), lamp(17, 5, 6, "archive"), lamp(28, 5, 5, "archive"), lamp(27, 13, 6, "archive")],
        guards=[guard("A", [(3, 2), (9, 2), (9, 6), (7, 6)], pace=3),
                guard("B", [(14, 3), (20, 3), (20, 6), (14, 6)]),
                guard("C", [(24, 12), (30, 12), (30, 15), (24, 15)], pace=3)],
        consoles=[console("copy-west", "征集数据库", 5, 3, "copy", 6),
                  console("copy-center", "合同数据库", 17, 4, "copy", 6),
                  console("copy-east", "清运数据库", 28, 13, "copy", 6),
                  console("broadcast", "公共传输台", 17, 13, "broadcast", 6, power="archive"),
                  console("archive-power", "档案总开关", 6, 12, "toggle", 1, group="archive")],
        objects=[obj("original", "馆藏原始誓词", 29, 3, False, reward=2,
                     text="‘受托保存，不得擅自毁弃。’ 这不是结尾，而是最初的约定。")],
        exits=[dict(pos=[30, 2], name="roof stair 屋顶梯"),
               dict(pos=[2, 14], name="readers' door 读者侧门", support=3)],
        brief="先复制三个数据库中的任意两个，再给公共传输台供电并完成广播。广播后只剩 120 拍离开；一路保住的支线证词决定谁会为你开门。",
        hint="每次复制需 6 拍，广播也需 6 拍。关总电路不会删除已复制资料；广播需要恢复供电。支持至少 3 可用入口侧门，否则去东北屋顶梯。",
        ending="传输台的绿灯熄灭时，城里的第一台打印机开始工作。"))
    return missions


CATALOG = build_catalog()
CONTENT_HASH = hashlib.sha256(json.dumps(CATALOG, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def mission(number):
    if type(number) is not int or not 0 <= number < len(CATALOG):
        raise ValueError("任务编号须为 0–7。")
    return deepcopy(CATALOG[number])


def validate_catalog():
    for m in CATALOG:
        grid = m["grid"]
        assert len(set(map(len, grid))) == 1, (m["id"], "ragged grid")
        for feature in sum((m[k] for k in ("doors", "lights", "objects", "consoles", "exits", "guards")), []):
            x, y = feature["pos"]
            assert grid[y][x] != "#", (m["id"], feature)
        for g in m["guards"]:
            for x, y in g["patrol"]:
                assert grid[y][x] != "#", (m["id"], g["id"], x, y)
        ids = [o["id"] for o in m["objects"] + m["consoles"]]
        assert len(ids) == len(set(ids)), (m["id"], "duplicate objective ID")
    return True
