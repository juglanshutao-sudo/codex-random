"""Interactive press game, save loader and line-by-line replay."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from press import SHIFTS, Shop, State, describe, quantities

HELP = """每刻选一个动作，输入中文或英文，字母订单号大小写皆可。
  排 A / set A      按 A 的版样拣足字模，占一个架；可以提前排
  印 A / print A    在交付窗口内印这份订单；相同版样可以连续加印
  拆 A / strip A    按版样拆整版，字模全部归盘；同版订单号通用
  歇 / wait         空过一刻
  hint              查看本刻最高可达净分和一步建议
  compare / 比单    比较每个动作的最高净分、可交组合和会失去的单
  board / help      重看字盘与单据 / 规则
  save 路径         保存到 JSON；可用 --load 续玩或 --replay 重放
  quit              离开
截止刻仍可交单，过期撤单。每单只收一次工钱；收工每个留版扣 2 分。"""


def board(shop, state):
    print(f"\n┌ {shop.spec['name']}　　第 {state.watch}/{shop.last} 刻"
          f"　　已收 {shop.earned(state)} 分　　过关线 {shop.target}")
    print("│ 字盘　" + quantities(shop.available(state)))
    forms = "　".join(f"「{w}」(拆 {shop.patterns[w]})" for w in state.forms)
    print(f"│ 版架　{len(state.forms)}/{shop.racks}　{forms or '空'}")
    print("└ 订单　编号 / 版样 / 收件人 / 可交刻 / 工钱 / 状态")
    possible = shop.opportunities(state)
    for i, o in enumerate(shop.orders):
        if state.done & (1 << i):
            label = "已交"
        elif state.watch > o.closes:
            label = "过期"
        elif o.id not in possible:
            label = f"已赶不上本单 · 最快第 {shop.earliest(state, o)} 刻"
            later = [other.id for other in shop.orders
                     if other.text == o.text and other.id in possible]
            if later:
                label += " · 同版仍可备 " + "/".join(later)
        elif state.watch < o.opens:
            label = "预告"
        elif o.text in state.forms:
            label = "可印" + (" · 今刻截单" if state.watch == o.closes else "")
        else:
            label = f"待排 · 最早第 {shop.earliest(state, o)} 刻可交"
        print(f"  {o.id}  {o.text}　{o.client}　[{o.opens}–{o.closes}]　+{o.fee}　{label}")
    actions = []
    for action in shop.actions(state):
        if action.startswith("set "):
            ident = action.split()[1]
            if ident not in possible:
                text = shop.orders[shop.by_id[ident]].text
                recipients = [o.id for o in shop.orders if o.text == text and o.id in possible]
                note = "备 " + "/".join(recipients) if recipients else "已无可交的同版单"
                action += f"（{note}）"
        actions.append(action)
    print("本刻可用　" + "  |  ".join(actions))


def compare(shop, state, planner):
    print(f"\n第 {state.watch} 刻比单　/　过关线 {shop.target}")
    print("本刻动作　｜最高净分｜一种最优走法还能交｜这一步会错过")
    for move, score, delivered, lost in shop.compare(state, planner):
        print(f"  {move:8}｜{score:4}　｜{'、'.join(delivered) or '无'}　｜{'、'.join(lost) or '无'}")
    print("最后一列指此前单独赶得上、走这一步便赶不上的订单。")


def closing(shop, state):
    won = shop.net(state) >= shop.target
    print("\n══ 收工结账 · " + shop.spec["name"] + " ══")
    settled = [o for i, o in enumerate(shop.orders) if state.done & (1 << i)]
    print("交件　" + "、".join(o.id + "「" + o.text + "」" for o in settled) if settled else "交件　无")
    missed = [o.id for i, o in enumerate(shop.orders) if not state.done & (1 << i)]
    print("撤单　" + ("、".join(missed) or "无"))
    print(f"工钱 {shop.earned(state)} − 留版 {len(state.forms)} × 2 = 净分 {shop.net(state)}")
    print(f"过关线 {shop.target}　" + ("交班成功" if won else "交班未达标"))


def save(path, shop, log):
    record = {"format": 1, "shift": shop.key, "sheet_sha256": shop.digest, "actions": log}
    path = Path(path)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         delete=False) as handle:
            tmp = Path(handle.name)
            json.dump(record, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or type(data.get("format")) is not int or data["format"] != 1:
        raise ValueError("不支持的存档格式。")
    key = data.get("shift")
    if not isinstance(key, str) or key not in SHIFTS:
        raise ValueError("存档中的班次不存在。")
    shop = Shop(key)
    if shop.digest != data.get("sheet_sha256"):
        raise ValueError("订单表与存档版本不同。")
    log = data.get("actions")
    if not isinstance(log, list) or len(log) > shop.last:
        raise ValueError("存档的行动数不合法。")
    states = [State()]
    for i, action in enumerate(log, 1):
        if not isinstance(action, str) or action not in shop.actions(states[-1]):
            raise ValueError(f"第 {i} 刻有非法动作。")
        states.append(shop.advance(states[-1], action))
    return shop, log, states


def main():
    parser = argparse.ArgumentParser(description="铅字归盘 · 单人回合策略")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--shift", choices=SHIFTS, help="选择班次，默认 spring")
    mode.add_argument("--load", metavar="FILE", help="从存档的下一刻续玩")
    mode.add_argument("--replay", metavar="FILE", help="逐刻重放一个存档")
    parser.add_argument("--record", metavar="FILE", help="每步自动保存至指定文件")
    parser.add_argument("--at", type=int, metavar="刻", help="配合 --replay，比对这一步落子前的全部选项")
    args = parser.parse_args()
    if args.at is not None and not args.replay:
        parser.error("--at 需配合 --replay 使用")
    if args.replay and args.record:
        parser.error("--replay 与 --record 不能同时使用")
    if args.replay or args.load:
        shop, log, states = load(args.replay or args.load)
    else:
        shop, log, states = Shop(args.shift or "spring"), [], [State()]
    print("铅字归盘　/　" + shop.spec["name"])
    print(shop.spec["setting"])
    if args.replay and args.at is not None:
        last_available = min(len(states), shop.last)
        if not 1 <= args.at <= last_available:
            parser.error(f"可复盘的时刻为 1 至 {last_available}")
        position = states[args.at - 1]
        board(shop, position)
        if args.at <= len(log):
            print("实走　" + log[args.at - 1])
        else:
            print("存档停在这一步，尚未落子。")
        compare(shop, position, shop.solver())
        return
    if args.replay:
        for before, action, after in zip(states, log, states[1:]):
            print(f"第 {before.watch:02d} 刻　{describe(shop, action)}"
                  f"　｜盘余 {quantities(shop.available(after))}　｜已收 {shop.earned(after)}")
        if states[-1].watch <= shop.last:
            print("存档停在下一刻，可用 --load 接班。")
            board(shop, states[-1])
        else:
            closing(shop, states[-1])
        return
    state = states[-1]
    if args.record:
        save(args.record, shop, log)
    print("排 A 排版，印 A 交单，拆 A 归盘。输入 help 查规则，hint 看一步建议，compare 比一比各走法。")
    print("每项操作花一刻；相同字序可以留版加印。收工每个留版扣 2 分。")
    planner = shop.solver()
    ended = state.watch > shop.last
    if ended:
        closing(shop, state)
    else:
        board(shop, state)
    while True:
        try:
            raw = input("交班后 [save 路径 / quit] > " if ended else "拣字台 > ").strip()
        except EOFError:
            if not ended:
                print("\n已离开；本班尚未结账。")
            break
        if not raw:
            continue
        command, *parts = raw.split(maxsplit=1)
        command = command.lower()
        if command in ("quit", "退出"):
            break
        if command == "help":
            print(HELP)
        elif command == "save":
            if not parts:
                print("用法：save 文件路径")
                continue
            try:
                save(parts[0], shop, log)
                print("已保存。")
            except OSError as error:
                print("保存失败：" + str(error))
        elif ended:
            print("本班已经结账。输入 save 路径 或 quit。")
        elif command in ("compare", "比单"):
            compare(shop, state, planner)
        elif command == "hint":
            value, _, action = planner(state)
            print(f"师傅批注　{action}（{describe(shop, action)}）。"
                  f"照最佳排程可达 {value} 分。")
        elif command == "board":
            board(shop, state)
        else:
            try:
                action = shop.interpret(state, raw)
            except ValueError as error:
                print(f"未动钟　{error}")
                continue
            next_state = shop.advance(state, action)
            if args.record:
                save(args.record, shop, log + [action])
            log.append(action)
            print(f"第 {state.watch} 刻　{describe(shop, action)}")
            state = next_state
            ended = state.watch > shop.last
            if ended:
                closing(shop, state)
            else:
                board(shop, state)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit("无法开始或保存：" + str(error))
    except KeyboardInterrupt:
        print("\n已离开拣字台。")
