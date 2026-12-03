"""An offline, single-row exhibition game. Run with --help for entry points."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import shlex
import sys
import tempfile

from pq import Impossible, initial, move, orient, reduce_tree, numbered_frontier

LIMIT = 40
SAMPLE = Path(__file__).parent / "examples" / "triangle.json"


def label(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError("名称和 ID 须为可打印的非空字符串")
    return value


@dataclass(frozen=True)
class Card:
    id: str
    items: tuple

    def record(self):
        return {"id": self.id, "items": list(self.items)}


def solve(ids, cards):
    tree = initial(ids)
    for card in cards:
        try:
            tree = reduce_tree(tree, card.items)
        except Impossible:
            return None
    return tree


def certificate(ids, cards):
    """Shrink to a deletion-minimal infeasible family. Retain deletion proofs."""
    core = list(cards)
    for card in cards:
        trial = [other for other in core if other != card]
        if solve(ids, trial) is None:
            core = trial
    repairs = []
    for card in core:
        tree = solve(ids, [c for c in core if c != card])
        repairs.append({"drop": card.id, "order": tree.frontier()})
    return {"cards": [card.record() for card in core], "repairs": repairs}


class Gallery:
    def __init__(self, exhibits):
        if not isinstance(exhibits, list) or not 1 <= len(exhibits) <= LIMIT:
            raise ValueError("一面墙需有 1 至 40 幅画")
        self.titles = {}
        for exhibit in exhibits:
            if not isinstance(exhibit, dict):
                raise ValueError("展品须有 id 和 title")
            key, title = label(exhibit.get("id")), label(exhibit.get("title"))
            if key in self.titles:
                raise ValueError(f"展品 ID 重复 {key}")
            self.titles[key] = title
        self.tree = initial(self.titles)
        self.cards = []
        self.reason = None
        self.first_failure = None

    def add(self, card_id, items):
        label(card_id)
        if len(self.cards) >= LIMIT or any(c.id == card_id for c in self.cards):
            raise ValueError("卡号须唯一，最多可保留 40 张卡")
        if not isinstance(items, (list, tuple)):
            raise ValueError("items 须为展品 ID 的数组")
        items = tuple(label(x) for x in items)
        if len(set(items)) != len(items) or not set(items) <= self.titles.keys():
            raise ValueError("一张卡上的展品 ID 须在墙上且各出现一次")
        card = Card(card_id, items)
        if self.tree is not None:
            try:
                current = self.tree.frontier()
                reduced = reduce_tree(self.tree, items)
                selected = set(items)
                positions = [i for i, item in enumerate(current) if item in selected]
                if not positions or positions[-1] - positions[0] + 1 == len(positions):
                    reduced = orient(reduced, current)
                self.tree = reduced
            except Impossible as err:
                self.tree, self.reason = None, str(err)
                self.first_failure = card_id
        self.cards.append(card)

    def rebuild(self, cards):
        tree = self.tree
        self.tree = initial(self.titles)
        self.cards, self.reason, self.first_failure = [], None, None
        for card in cards:
            self.add(card.id, card.items)
        if tree is not None and self.tree is not None:
            self.tree = orient(self.tree, tree.frontier())

    def drop(self, card_id):
        if card_id not in [c.id for c in self.cards]:
            raise ValueError("未找到这张标签卡")
        self.rebuild([card for card in self.cards if card.id != card_id])

    def isolate(self):
        if self.tree is not None:
            raise ValueError("当前展墙可行，没有冲突卡")
        cert = certificate(self.titles, self.cards)
        keys = {c["id"] for c in cert["cards"]}
        self.rebuild([card for card in self.cards if card.id in keys])

    def status(self):
        report = {"active": [c.id for c in self.cards]}
        if self.tree is None:
            return {**report, "count": 0, "tree": None, "order": None,
                    "first_failure": self.first_failure, "reason": self.reason, "conflict": certificate(self.titles, self.cards)}
        return {**report, "count": self.tree.count(), "tree": self.tree.record(),
                "order": self.tree.frontier()}

    def record(self):
        return {"exhibits": [{"id": k, "title": v} for k,v in self.titles.items()],
                "cards": [c.record() for c in self.cards],
                "order": self.tree.frontier() if self.tree is not None else None}


def load(path, history=False):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("存档最外层须是 JSON 对象")
    game = Gallery(data.get("exhibits"))
    cards = data.get("cards", [])
    if not isinstance(cards, list):
        raise ValueError("cards 须为数组")
    rounds = [game.status()] if history else []
    for card in cards:
        if not isinstance(card, dict):
            raise ValueError("标签卡须有 id 和 items")
        game.add(card.get("id"), card.get("items"))
        if history:
            rounds.append(game.status())
    if data.get("order") is not None:
        order = data["order"]
        if game.tree is None or not isinstance(order, list) or not all(isinstance(x, str) for x in order):
            raise ValueError("保存的叶序无效")
        game.tree = orient(game.tree, order)
        if history:
            rounds[-1] = game.status()
    return game, rounds


def save(game, path):
    target = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                     delete=False) as handle:
        tmp = Path(handle.name)
        try:
            json.dump(game.record(), handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)


def ids_line(ids):
    return shlex.join(ids)


def tree_text(record):
    if isinstance(record, str):
        return shlex.quote(record)
    kind, children = next(iter(record.items()))
    return f"{kind}(" + " ".join(map(tree_text, children)) + ")"


def show(report, interactive=False):
    print(f"挂法 {report['count']} 种")
    if report["tree"] is not None:
        print("展墙", ids_line(report["order"]))
        print("分组", tree_text(report["tree"]))
    else:
        print("首次无法连挂的卡", shlex.quote(report["first_failure"]), "·", report["reason"])
        cert = report["conflict"]
        print("极小冲突卡", ids_line([c["id"] for c in cert["cards"]]))
        print("只保留上述冲突卡时，分别取下一张的展墙")
        for row in cert["repairs"]:
            print("  取下", shlex.quote(row["drop"]), "→", ids_line(row["order"]))
        if interactive:
            print("输入 isolate 可单独复演这组卡，再用 drop 取下一张。")


def nodes(node, path="r"):
    if node.kind == "L":
        return
    chunks = ["[" + ids_line(c.frontier()) + "]" for c in node.children]
    print(path, node.kind, "  ".join(f"{i} {s}" for i,s in enumerate(chunks, 1)))
    for i, child in enumerate(node.children, 1):
        nodes(child, f"{path}.{i}")


def address(path):
    root, *indices = path.split(".")
    if root != "r" or any(not i.isdecimal() or int(i) < 1 for i in indices):
        raise ValueError("节点路径形如 r 或 r.2")
    return [int(i)-1 for i in indices]


HELP = """操作                        结果
show / cards / nodes        查看挂法、在场标签或可操作的分组编号
add 卡号 展品ID ...         增加一组必须连挂的画；省略展品表示空卡
p 节点 子项编号 ...         在 P 组里按所给编号重排全部子组
q 节点                      翻转 Q 组的子组顺序
pick 序号                   跳到一种合法挂法（从 1 开始），同一约简树下可重放
drop 卡号                   取下指定卡，重新求解全墙
isolate                     仅保留报告中的极小冲突卡，以便逐张取下
save 路径                   保存题目、卡片和当前展墙
help / quit                 显示操作或结束。含空格的 ID、路径可用引号括起。"""


def execute(game, args):
    if not args:
        return
    cmd, *tail = args
    if cmd == "help" and not tail:
        print(HELP)
        return
    if cmd == "cards" and not tail:
        for c in game.cards:
            print(shlex.quote(c.id), "→", ids_line(c.items) or "∅")
        if not game.cards:
            print("暂无标签卡")
        return
    if cmd == "nodes" and not tail:
        if game.tree is None:
            raise ValueError("先取下冲突标签，才能重排")
        if game.tree.kind == "L":
            print("只有一幅画，没有可重排的分组")
        nodes(game.tree)
        return
    if cmd == "save" and len(tail) == 1:
        save(game, tail[0])
        print("已保存", tail[0])
        return
    if cmd == "pick" and len(tail) == 1:
        if game.tree is None:
            raise ValueError("先取下冲突卡，再选择挂法")
        game.tree = orient(game.tree, numbered_frontier(game.tree, int(tail[0]) - 1))
    elif cmd == "add" and tail:
        game.add(tail[0], tail[1:])
    elif cmd == "drop" and len(tail) == 1:
        game.drop(tail[0])
    elif cmd == "isolate" and not tail:
        game.isolate()
    elif (cmd == "q" and len(tail) == 1) or (cmd == "p" and len(tail) >= 2):
        if game.tree is None:
            raise ValueError("请先恢复可行挂法")
        game.tree = move(game.tree, address(tail[0]), cmd.upper(), [int(i)-1 for i in tail[1:]])
    elif cmd != "show" or tail:
        raise ValueError("命令或参数有误，输入 help 查看用法")
    show(game.status(), interactive=True)


def play(game):
    print("不能拆散的展墙  /  单排展厅")
    print("展品", "  ".join(f"{k}〈{v}〉" for k,v in game.titles.items()))
    print("输入 help 查看操作，nodes 查看组号。")
    show(game.status(), interactive=True)
    while True:
        try:
            args = shlex.split(input("展墙 › "))
            if args == ["quit"]:
                return
            execute(game, args)
        except (EOFError, KeyboardInterrupt):
            print()
            return
        except (OSError, ValueError) as err:
            print("操作未完成。", err)


def main(argv=None):
    ap = argparse.ArgumentParser(description="不能拆散的展墙 · 离线 PQ 树教学展厅")
    sub = ap.add_subparsers(dest="command", required=True)
    for name, desc in [("demo", "复演内置三卡冲突"), ("run", "逐轮读取 JSON"),
                       ("play", "打开交互展墙")]:
        parser = sub.add_parser(name, help=desc)
        if name == "run":
            parser.add_argument("file")
        if name == "play":
            parser.add_argument("file", nargs="?")
        else:
            parser.add_argument("--json", action="store_true", help="输出逐轮结构化报告")
    args = ap.parse_args(argv)
    try:
        if args.command == "play":
            game, _ = load(args.file or SAMPLE)
            if args.file is None:
                game.rebuild([])
            play(game)
        else:
            game, rounds = load(SAMPLE if args.command == "demo" else args.file, history=True)
            if args.json:
                print(json.dumps(rounds, ensure_ascii=False, indent=2))
            else:
                for i, report in enumerate(rounds):
                    print(f"\n第 {i} 轮", "· 开馆" if i == 0 else f"· 添加 {game.cards[i-1].id}")
                    show(report)
        return 0
    except (OSError, ValueError) as err:
        print("展墙无法打开。", err, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
