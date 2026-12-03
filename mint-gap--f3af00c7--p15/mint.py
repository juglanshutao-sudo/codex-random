"""铸数棋。Python 3.10+, standard library."""
import argparse
from collections import Counter, deque
from functools import lru_cache
import json
from pathlib import Path
import sys

MAX_BOARD = 512
PROOF_LIMIT = 12


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Board:
    def __init__(self, limit):
        require(type(limit) is int and 1 <= limit <= MAX_BOARD, "上限须为 1 至 512 的整数")
        self.limit = limit
        self.moves = []
        self.parent = [None] * (limit + 1)
        self.parent[0] = (0, 0)
        self.finished = False

    @property
    def player(self):
        return 1 + len(self.moves) % 2

    def gaps(self):
        return [n for n in range(1, self.limit + 1) if self.parent[n] is None]

    def play(self, move):
        require(not self.finished, "棋局已结束")
        require(type(move) is int and 1 <= move <= self.limit, "落子越界或不是整数")
        if self.parent[move] is not None:
            raise ValueError(self.explain(move))
        self.moves.append(move)
        if move == 1:
            self.finished = True
            return
        # Ascending totals allow repeatedly using a coin placed this turn.
        for n in range(move, self.limit + 1):
            if self.parent[n] is None and self.parent[n - move] is not None:
                self.parent[n] = (move, len(self.moves))

    def coins(self, target):
        require(type(target) is int and 1 <= target <= self.limit, "查询数字越界")
        require(self.parent[target] is not None, "该数仍为空缺")
        coins = []
        while target:
            coin, _ = self.parent[target]
            coins.append(coin)
            target -= coin
        return sorted(coins)

    def explain(self, target):
        require(type(target) is int and 1 <= target <= self.limit, "查询数字越界")
        if self.parent[target] is None:
            if target == 1:
                return "1 是毒币，选择者立即负。"
            return f"{target} 尚不能由旧币组成。"
        turn = self.parent[target][1]
        counts = Counter(self.coins(target))
        expr = " + ".join(f"{n}×{c}" if c > 1 else str(n) for n, c in counts.items())
        return (f"{target} = {expr}。第 {turn} 手玩家 {1 + (turn-1)%2} "
                f"选 {self.moves[turn-1]} 时首次封锁。")

    def record(self):
        return {"format": "mint-gap/1", "limit": self.limit, "moves": self.moves.copy()}


def restore(data):
    require(type(data) is dict and data.get("format") == "mint-gap/1", "无法识别棋谱格式")
    board = Board(data.get("limit"))
    moves = data.get("moves")
    require(type(moves) is list and len(moves) <= board.limit, "棋谱落子列表有误")
    for turn, move in enumerate(moves, 1):
        try:
            board.play(move)
        except ValueError as err:
            raise ValueError(f"棋谱第 {turn} 手无效，{err}") from err
    return board


def describe(board):
    if board.finished:
        return f"终局。玩家 {3 - board.player} 选了 1，玩家 {board.player} 胜。"
    gaps = board.gaps()
    if gaps == [1]:
        return f"只剩 1。轮到玩家 {board.player}，必须选 1 并落败。"
    return f"轮到玩家 {board.player}。可选 {' '.join(map(str, gaps))}（1 为毒币）"


def extend(mask, coin, cap):
    for n in range(coin, cap + 1):
        if mask & (1 << (n - coin)):
            mask |= 1 << n
    return mask


def make_proof(board):
    require(not board.finished, "终局已发生，无待判定玩家")
    cap = board.limit
    require(cap <= PROOF_LIMIT, f"精确提示和证明适用于 M ≤ {PROOF_LIMIT}")
    start = sum(1 << n for n, parent in enumerate(board.parent) if parent is not None)

    def safe(mask):
        return (n for n in range(2, cap + 1) if not mask & (1 << n))

    @lru_cache(None)
    def winning_move(mask):
        return next((n for n in safe(mask) if winning_move(extend(mask, n, cap)) is None), None)

    def tree(mask):
        move = winning_move(mask)
        if move is not None:
            return {"outcome": "W", "edges": [{"move": move, "next": tree(extend(mask, move, cap))}]}
        edges = [{"move": 1, "poison": True}]
        edges.extend({"move": n, "next": tree(extend(mask, n, cap))} for n in safe(mask))
        return {"outcome": "L", "edges": edges}

    return {"format": "mint-gap-proof/1", "position": board.record(), "tree": tree(start)}


def legal_oracle(cap, coins):
    seen = {0}
    queue = deque([0])
    while queue:
        total = queue.popleft()
        for coin in coins:
            value = total + coin
            if value <= cap and value not in seen:
                seen.add(value)
                queue.append(value)
    return set(range(1, cap + 1)) - seen


def check_proof(doc):
    require(type(doc) is dict and doc.get("format") == "mint-gap-proof/1", "未知证明格式")
    board = restore(doc.get("position"))
    require(not board.finished and board.limit <= PROOF_LIMIT, "起点不在证明范围")
    nodes = 0

    def check(node, coins):
        nonlocal nodes
        nodes += 1
        require(type(node) is dict and node.get("outcome") in ("W", "L"), "非法节点")
        edges = node.get("edges")
        require(type(edges) is list and len(edges) <= board.limit, "非法回应列表")
        ids = []
        for edge in edges:
            require(type(edge) is dict and type(edge.get("move")) is int, "非法回应")
            ids.append(edge["move"])
        gaps = legal_oracle(board.limit, coins)
        win = node["outcome"] == "W"
        if win:
            require(len(ids) == 1 and ids[0] != 1 and ids[0] in gaps, "胜证缺少合法制胜手")
        else:
            require(len(set(ids)) == len(ids) and set(ids) == gaps, "败证必须覆盖每种合法回应")
        for edge, n in zip(edges, ids):
            if n == 1:
                require(edge == {"move": 1, "poison": True} and edge.get("poison") is True,
                        "毒币边必须标明立即负")
            else:
                require(set(edge) == {"move", "next"}, "回应必须有一个子树")
                child = check(edge["next"], coins + [n])
                require(child == ("L" if win else "W"), "子树胜负与父节点矛盾")
        return node["outcome"]

    return check(doc.get("tree"), board.moves), nodes


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def from_args(args):
    return restore({"format": "mint-gap/1", "limit": args.limit, "moves": args.moves})


def replay(board):
    current = Board(board.limit)
    print(f"铸数棋 · 棋谱回放　M={board.limit}")
    for turn, move in enumerate(board.moves, 1):
        player = current.player
        before = set(current.gaps())
        current.play(move)
        blocked = sorted(before - set(current.gaps()))
        print(f"{turn:>2}. 玩家 {player} → {move}　新增封锁 {' '.join(map(str, blocked)) or '无'}")
    print(describe(current))


def play(board, save):
    print("铸数棋 · 双人对局　输入数字落子，? N 查封锁，hint 查胜负，q 离开。")
    if save:
        write_json(save, board.record())
    print(describe(board))
    while not board.finished:
        try:
            cmd = input("铸币> ").strip()
        except EOFError:
            break
        if cmd == "q":
            break
        try:
            if cmd.startswith("?"):
                print(board.explain(int(cmd[1:].strip())))
            elif cmd == "hint":
                tree = make_proof(board)["tree"]
                if tree["outcome"] == "W":
                    print("可制胜，选", tree["edges"][0]["move"])
                else:
                    print("精确判定：轮到的一方必败。")
            else:
                board.play(int(cmd))
                if save:
                    write_json(save, board.record())
                print(describe(board))
        except ValueError as err:
            print("未执行。", err)


def main(argv=None):
    parser = argparse.ArgumentParser(description="铸数棋 · 有界 Sylver Coinage")
    cmds = parser.add_subparsers(dest="action", required=True)
    for name in ("play", "proof", "board"):
        p = cmds.add_parser(name)
        p.add_argument("--limit", type=int, default=12)
        p.add_argument("--moves", nargs="*", type=int, default=[])
        if name == "play":
            p.add_argument("--save", help="自动保存棋谱 JSON")
            p.add_argument("--resume", help="从棋谱恢复（沿用棋谱的 M 与先后手）")
        if name == "proof":
            p.add_argument("--out", required=True)
    for name in ("replay", "check"):
        cmds.add_parser(name).add_argument("file")
    cmds.add_parser("demo")
    args = parser.parse_args(argv)
    if args.action == "demo":
        b = Board(12)
        for move in (4, 5, 11, 6, 7, 3, 2):
            b.play(move)
        replay(b)
        print(b.explain(12))
        print("残局证明", check_proof(make_proof(b)))
        b.play(1)
        print(describe(b))
    elif args.action == "check":
        outcome, nodes = check_proof(read_json(args.file))
        print(f"证明通过。当前方 {outcome}，已核对 {nodes} 个局面节点。")
    elif args.action == "replay":
        replay(restore(read_json(args.file)))
    elif args.action == "play":
        play(restore(read_json(args.resume)) if args.resume else from_args(args), args.save)
    elif args.action == "proof":
        proof = make_proof(from_args(args))
        print("当前方胜负与已核对节点数", check_proof(proof))
        write_json(args.out, proof)
    else:
        b = from_args(args)
        print(describe(b))
        for n in range(1, b.limit + 1):
            if b.parent[n] is not None:
                print(b.explain(n))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RecursionError) as error:
        sys.exit(f"输入或文件错误：{error}")
