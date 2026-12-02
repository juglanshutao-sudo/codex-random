"""Terminal-first presentation: a known blueprint, observed actors, dated memories."""
import unicodedata
from .content import CATALOG
from .perception import DIRS, MATERIALS, add, distance, key, tile
from .engine import GameError, coord

MODE = {"patrol": "巡逻", "suspicious": "疑心", "investigate": "调查", "search": "搜索", "chase": "追逐", "return": "回返",
        "perimeter": "去守外围", "watch": "外围观察"}
ARROWS = {"n": "^", "e": ">", "s": "v", "w": "<"}
HELP = """闭馆之后 · 命令帮助（输入时世界暂停）
方向 n/e/s/w 或 h/j/k/l；creep e / walk e / run e 显式选择本步步态。
stance creep|walk|run 切换默认步态，不耗时。潜行/步行/奔跑为 3/2/1 拍。
wait [1–30] 或 . 等待；listen 静听一拍。一次动作中的每拍守卫都会行动。
peek 方向 探看一拍，身体不动；可从相邻门缝观察。下一耗时动作收回。
use [ID|方向] 使用相邻门、灯、开关或终端。多个对象时必须指定 ID。
take [ID] 收起相邻档案（2 拍；重物 3 拍）；drop ID 放在脚下（1 拍）。
throw x y 花 1 硬币，向 6 格内无遮挡落点投掷（噪声 16，1 拍）。
smoke 花 1 烟雾，半径 2，部署后余 8 拍；遮断双方视线但不隔声。
cover lampN 花 1 遮光布，仅遮盖一盏灯；use lampN 则切换其共享电路。
jam 门ID 花 1 门楔；只限关闭的门。守卫推 4 次后才能打开。
extract 站在可用 E，完成主目标后撤离（1 拍）；retreat 放弃，不解锁。
retreat 可从原入口或可用出口进行；已消耗装备计入战役。
restart 恢复本关出发时的物资/奖励与时间。hub 结束任务后返回任务间。
campaign 查看解锁；next 出发下个可用任务；start 0–7 指定任务。
buy coin|cloth|smoke|wedge [数量] 任务间补给；单价 1/2/3/2。
look / map 重画；goals 目标与出口；brief 本关说明；inventory 装备/档案。
inspect x y 查看格子、对象 ID 和当前可见风险；forecast 方向 预估一步成本。
log 最近事件；intel 已听到的协作/有效期；journal 档案；help / ? 本页。
save [路径] 原子保存；load 路径 校验并读取；export 路径 导出精确回放。
quit / q 保存并退出；--no-save 时退出不自动保存，显式 save 仍可用。
键盘模式：WASD/箭头移动，C 切步态，E 使用，G 拿取，X 撤离，. 等待，
? 帮助，: 输入完整行命令，Q 保存退出。投掷等精细动作使用 : 命令。
地图 #墙 .石地 ,地毯 =金属 :碎玻璃 v通风道 D关门 /开门 S灯 s灭灯
K终端 k已完成 X主档案 o支线 E出口 @你 ^>v<可见守卫 !可见守卫威胁格
? 是守卫最后被看见的旧位置；不是实时追踪。看不到的守卫不会画出来。
灯、门、终端的位置来自事先取得的平面图；门状态只在亲眼看到时更新。
错误命令不会耗时。forecast 只是当前资料推算，守卫下一拍还会转身。
"""


def width_of(text):
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def wrap(text, width=80):
    lines = []
    for line in str(text).splitlines() or [""]:
        current, used = "", 0
        for char in line:
            cw = width_of(char)
            if used+cw > width and current:
                lines.append(current)
                current, used = "", 0
            current += char
            used += cw
        lines.append(current)
    return lines


def map_cells(session):
    w, m = session.world, session.definition()
    cells = [list(row) for row in m["grid"]]
    visible = {tuple(p) for p in w["visible"]}
    seen_guards = [g for g in w["guards"] if tuple(g["pos"]) in visible]
    for p in visible:
        x, y = p
        if cells[y][x] in MATERIALS and any(session.guard_sees(g, p) for g in seen_guards):
            cells[y][x] = "!"
    for k, d in w["doors"].items():
        x, y = d["pos"]
        cells[y][x] = "/" if w["known_doors"].get(k, False) else "D"
    for light in w["lights"]:
        x, y = light["pos"]
        cells[y][x] = "S" if w["circuits"][light["group"]] and not light["covered"] else "s"
    for c in m["consoles"]:
        x, y = c["pos"]
        cells[y][x] = "k" if c.get("flag", c["id"]) in w["flags"] else "K"
    for o in w["objects"]:
        if not o["carried"]:
            x, y = o["pos"]
            cells[y][x] = "X" if o["main"] else "o"
    for e in m["exits"]:
        x, y = e["pos"]
        cells[y][x] = "E"
    for cloud in w["smoke"]:
        for y, row in enumerate(cells):
            for x, value in enumerate(row):
                if value in MATERIALS and distance((x, y), cloud["pos"]) <= cloud["radius"]:
                    cells[y][x] = "~"
    for memory in w["memory"].values():
        p = tuple(memory["pos"])
        if memory["seen"] != w["tick"] and p not in visible:
            cells[p[1]][p[0]] = "?"
    for g in seen_guards:
        x, y = g["pos"]
        cells[y][x] = ARROWS[g["facing"]]
    x, y = w["player"]
    cells[y][x] = "@"
    return cells


def goals(session):
    m, w = session.definition(), session.world
    count = sum(o["main"] and o["carried"] for o in w["objects"])
    lines = [f"{m['id']} · {m['title']} | 主档案 {count}/{m['required']}（达到所需数量即可）"]
    for o in w["objects"]:
        lines.append(f"[{'x' if o['carried'] else ' '}] {'主' if o['main'] else '支'} {o['name']} · {o['id']} {coord(o['pos'])} 重量 {o['weight']}")
    if m.get("required_flag"):
        lines.append(f"[{'x' if m['required_flag'] in w['flags'] else ' '}] 必需：{m['required_flag']}；先任意两个 copy，再广播。")
    for c in m["consoles"]:
        marker = c.get("flag", c["id"])
        lines.append(f"[{'x' if marker in w['flags'] else ' '}] K {c['name']} · {c['id']} {coord(c['pos'])} / {c['cost']} 拍")
    lines.append("出口（必须站在 E 上输入 extract；动作需 1 拍）：")
    for e in m["exits"]:
        lines.append(f"  {coord(e['pos'])} {e['name']}：{session._exit_ready(e) or '可用'}")
    lines.append("支线和超额主档案只在成功撤离后贡献支持。放弃用 retreat。")
    return "\n".join(lines)


def inventory(session):
    stock = session.world["inventory"] if session.world else session.campaign["stock"]
    lines = ["装备 · "+" / ".join(f"{name} {count}" for name, count in stock.items()),
             f"负重 {session.weight()}：3 起不可穿通风道；3 / 5 起每步多 1 / 2 拍及额外声音。"]
    if session.world:
        carried = [o for o in session.world["objects"] if o["carried"]]
        lines += [f"{o['id']} · {o['name']} / 重量 {o['weight']}" for o in carried]
        if not carried:
            lines.append("尚未携带档案。")
    return "\n".join(lines)


def campaign(session):
    c = session.campaign
    stock = session.world["inventory"] if session.active else c["stock"]
    lines = ["SHUTTERWATCH / 闭馆之后 · 任务间", "清空馆藏之前，把仍然有人需要的记忆带出去。",
             f"完成 {len(c['completed'])}/8 · 公共支持 {c['support']} · 补给额度 {c['credits']}",
             "装备 "+" / ".join(f"{k} {v}" for k, v in stock.items())]
    for m in CATALOG:
        state = "完成" if m["id"] in c["completed"] else "可出发" if m["id"] in session.available() else "待解锁"
        need = ",".join(map(str, m["requires"])) or "无"
        lines.append(f"{m['id']} [{state}] {m['title']} · 前置 {need}")
    lines += ["start N / next 出发 · buy coin|cloth|smoke|wedge [数量]（单价 1/2/3/2）",
              "支线证据和多取的主档案提升支持；最终 0–2 / 3–6 / 7+ 为三个结局。",
              "help 帮助 · journal 已带回的证据 · save 保存 · quit 退出"]
    if session.config["practice"] is not None:
        lines.append("练习档：全部关卡可选，与正式战役保存位置分开。")
    if c["finished"]:
        lines.append(session.epilogue())
    return "\n".join(lines)


def frame(session, width=80, height=None, color=False):
    if session.world is None:
        return "\n".join(wrap(campaign(session), width))
    w, m = session.world, session.definition()
    lines = [f"SHUTTERWATCH / 闭馆之后     {m['id']:02d} · {m['title']}", m["subtitle"],
             f"t {w['tick']:03d} | {w['status']} | {w['stance']} | @{coord(w['player'])} | 重 {session.weight()} | 支持 {session.campaign['support']}"]
    if w["deadline"] is not None:
        lines.append(f"期限 t{w['deadline']} · 余 {max(0, w['deadline']-w['tick'])} 拍（撤离也需一拍）")
    cells = map_cells(session)
    gap = " " if width >= len(cells[0])*2+4 else ""
    lines += ["   "+gap.join(str(x//10) if x % 10 == 0 else " " for x in range(len(cells[0]))),
              "   "+gap.join(str(x % 10) for x in range(len(cells[0])))]
    seen = {tuple(g["pos"]) for g in w["guards"] if list(g["pos"]) in w["visible"]}
    for y, row in enumerate(cells):
        glyphs = [f"\x1b[91m{char}\x1b[0m" if color and (x, y) in seen else char for x, char in enumerate(row)]
        lines.append(f"{y:02d} "+gap.join(glyphs))
    lines += ["@你  ^>v<守卫  !当前威胁  ?旧位置  D门 /开  S灯 s灭  K终端",
              "X主档案 o支线 E出口 | .石地 ,地毯 =金属 v通风道 ~烟雾"]
    if m.get("required_flag"):
        lines.append(f"数据库 {sum(f.startswith('copy-') for f in w['flags'])}/2 · 广播 {'完成' if 'broadcast' in w['flags'] else '未完成'} · goals 查看出口")
    else:
        count = sum(o["main"] and o["carried"] for o in w["objects"])
        lines.append(f"主档案 {count}/{m['required']} · {'回到可用 E 输入 extract' if session.goals_met() else '到 X 旁 take ID；goals 查看目标'}")
    if m["id"] == 0 and session.active:
        if session.goals_met():
            guide = "课程 4：档案已拿到，回 E (2,8) 输入 extract。"
        elif w["player"][0] >= 11:
            guide = "课程 3：X 在 (13,8)；相邻时 take lesson，拿到后原路撤离。"
        elif w["known_doors"].get("10,6"):
            guide = "课程 2：门已开，穿过门格；离开门槛后可以 use annex 关门。"
        elif distance(w["player"], (10, 6)) <= 1:
            guide = "课程 2：peek e 探看门后；use annex 开门。门会挡住视线并吸收声音。"
        elif w["lights"][0]["covered"] or not w["circuits"][w["lights"][0]["group"]]:
            guide = "课程 2：灯已熄灭，向东走到门 (10,6) 身旁；peek e 探看，再 use annex。"
        elif distance(w["player"], (7, 6)) <= 1:
            guide = "课程 1：use lamp0 关闭身旁的灯；随后向东去门 (10,6)。"
        else:
            guide = "课程 1：creep e 向东；4 次 e、2 次 n，到灯 (7,6) 身旁。help 完整帮助。"
        lines += wrap(guide, width)
    visible_guards = [g for g in w["guards"] if list(g["pos"]) in w["visible"]]
    if visible_guards:
        lines.append("可见："+" / ".join(f"{g['id']}{ARROWS[g['facing']]}{coord(g['pos'])} {MODE[g['mode']]} {g['suspicion']}" for g in visible_guards))
    else:
        lines.append("当前未看见守卫；平面图不透露他们的实时位置。")
    if w["peek"]:
        lines.append(f"探看原点 {coord(w['peek'])}；身体仍在 {coord(w['player'])}。")
    if w["heard_reports"]:
        report = w["heard_reports"][-1]
        age, remaining = w["tick"]-report["evidence_tick"], report["expires"]-w["tick"]
        state = "已过期" if remaining <= 0 else f"{'新鲜' if age < 8 else '已变旧'}，余 {remaining} 拍"
        lines.append(f"听闻 {report['speaker']}：t{report['evidence_tick']} 线索已 {age} 拍，{state}；intel 查记录")
    if not session.active:
        lines += wrap("结果："+w["reason"], width)
        if session.campaign["finished"]:
            lines += wrap(session.epilogue(), width)
        lines.append("campaign 查看进度 · next 继续 · restart 本关重来 · hub 补给 · quit")
    else:
        lines.append("n/e/s/w 移动 · peek e · use ID · take ID · goals · help · Q保存退出")
    events = []
    for event in w["log"][-3:]:
        events += wrap(f"t{event['tick']:03d} {event['text']}", width)
    budget = 4 if height is None else max(1, height-len(lines)-2)
    lines += events[-budget:]
    return "\n".join(line if "\x1b" in line else "\n".join(wrap(line, width)) for line in lines)


def inspect(session, x, y):
    w, m = session.world, session.definition()
    if not 0 <= y < len(m["grid"]) or not 0 <= x < len(m["grid"][0]):
        raise GameError("坐标不在平面图中。")
    p, material = (x, y), tile(m["grid"], (x, y))
    lines = [f"{coord(p)} · "+("墙" if material == "#" else MATERIALS[material]["name"])]
    if material != "#":
        step = MATERIALS[material]["step"]
        lines.append(f"基础脚步声：creep {max(0, step-4)} / walk {step} / run {step+5}；负重另外增加。")
    d = w["doors"].get(key(p))
    if d:
        lines.append(f"门 ID {d['id']}；最后已知{'打开' if w['known_doors'].get(key(p)) else '关闭'}。")
    for i, light in enumerate(w["lights"]):
        if tuple(light["pos"]) == p:
            lines.append(f"灯 ID lamp{i}，电路 {light['group']}；use 切整条电路，cover 只遮此灯。")
    for o in m["consoles"]+w["objects"]:
        if tuple(o["pos"]) == p:
            lines.append(f"{o['name']} · ID {o['id']} · {'use' if 'effect' in o else 'take'}")
    if list(p) in w["visible"]:
        seen = [g for g in w["guards"] if g["pos"] in w["visible"]]
        threats = [g["id"] for g in seen if session.guard_sees(g, p)]
        lines.append(f"当前可见；光照 {session.lit(p)}/2；已看见的守卫威胁：{','.join(threats) or '无'}。")
    else:
        lines.append("这里仅有平面图资料；实时守卫与危险未知。")
    return "\n".join(lines)


def forecast(session, direction):
    session.require_active()
    q = add(session.world["player"], DIRS[session._direction(direction)])
    material = tile(session.definition()["grid"], q)
    if material == "#":
        return "前方是墙，移动不会执行。"
    load = session.weight()//3 if session.weight() < 5 else 2
    stance = session.world["stance"]
    ticks = {"creep": 3, "walk": 2, "run": 1}[stance]+load
    noise = max(0, MATERIALS[material]["step"]+{"creep": -4, "walk": 0, "run": 5}[stance])+load*2
    return f"本步 {stance}：{ticks} 拍，噪声 {noise}。\n"+inspect(session, *q)+"\n这是当前观察下的估计；期间守卫会移动或转身，不能保证安全。"


def intel(session):
    if session.world is None or not session.world["heard_reports"]:
        return "尚未听到协作报告。未听到不等于守卫没有交流。"
    lines = ["听闻记录（历史喊话；年龄由当前时间计算，不追踪隐藏守卫）："]
    for event in session.world["heard_reports"]:
        age = session.world["tick"]-event["evidence_tick"]
        remaining = event["expires"]-session.world["tick"]
        status = f"已于 t{event['expires']} 过期" if remaining <= 0 else f"余 {remaining} 拍，t{event['expires']} 失效"
        role = "调查" if event["role"] == "investigator" else "守外围"
        post = " → "+coord(event["post"]) if event["post"] else ""
        lines.append(f"听见于 t{event['tick']}：{event['speaker']} {role}{post}；线索 {coord(event['anchor'])} "
                     f"来自 t{event['evidence_tick']}，已 {age} 拍，{status}。")
    lines.append("报告两拍后被同伴采用；声音线索 18 拍、目击 24 拍失效；8 拍后外围扩大。")
    return "\n".join(lines)
