"""铸数棋。Python 3.10+, standard library."""
import argparse
from collections import Counter, deque
from functools import lru_cache
import json
import os
import tempfile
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


def make_proof(board, encoding="tree"):
    require(not board.finished, "终局已发生，无待判定玩家")
    cap = board.limit
    require(cap <= PROOF_LIMIT, f"精确提示和证明适用于 M ≤ {PROOF_LIMIT}")
    start = sum(1 << n for n, parent in enumerate(board.parent) if parent is not None)

    def safe(mask):
        return (n for n in range(2, cap + 1) if not mask & (1 << n))

    @lru_cache(None)
    def winning_move(mask):
        return next((n for n in safe(mask) if winning_move(extend(mask, n, cap)) is None), None)

    require(encoding in ("tree", "dag"), "未知导出格式")
    shared = {}

    def build(mask):
        key = hex(mask)
        if encoding == "dag" and key in shared:
            return key
        move = winning_move(mask)
        win = move is not None
        edges = [] if win else [{"move": 1, "poison": True}]
        for n in ([move] if win else safe(mask)):
            child = build(extend(mask, n, cap))
            edges.append({"move": n, ("to" if encoding == "dag" else "next"): child})
        node = {"outcome": "W" if win else "L", "edges": edges}
        if encoding == "tree":
            return node
        shared[key] = node
        return key

    root = build(start)
    if encoding == "dag":
        return {"format": "mint-gap-dag/1", "position": board.record(), "root": root, "nodes": shared}
    return {"format": "mint-gap-proof/1", "position": board.record(), "tree": root}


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
    require(type(doc) is dict and doc.get("format") in ("mint-gap-proof/1", "mint-gap-dag/1"),
            "未知证明格式")
    board = restore(doc.get("position"))
    require(not board.finished and board.limit <= PROOF_LIMIT, "起点不在证明范围")
    dag = doc["format"] == "mint-gap-dag/1"
    records = doc.get("nodes")
    if dag:
        require(type(records) is dict and 0 < len(records) <= 2 ** board.limit, "非法状态表")
    verified = {}
    count = 0

    def check(ref, coins):
        nonlocal count
        gaps = legal_oracle(board.limit, coins)
        if dag:
            mask = sum(1 << i for i in range(board.limit + 1) if i not in gaps)
            require(ref == hex(mask) and ref in records, "状态引用与重算闭包不符")
            if ref in verified:
                return verified[ref]
            node = records[ref]
        else:
            node = ref
        count += 1
        require(type(node) is dict and node.get("outcome") in ("W", "L"), "非法节点")
        edges = node.get("edges")
        require(type(edges) is list and len(edges) <= board.limit, "非法回应列表")
        ids = []
        for edge in edges:
            require(type(edge) is dict and type(edge.get("move")) is int, "非法回应")
            ids.append(edge["move"])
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
                child_key = "to" if dag else "next"
                require(set(edge) == {"move", child_key}, "回应缺少唯一后继")
                child = check(edge[child_key], coins + [n])
                require(child == ("L" if win else "W"), "子树胜负与父节点矛盾")
        if dag:
            verified[ref] = node["outcome"]
        return node["outcome"]

    root = check(doc.get("root" if dag else "tree"), board.moves)
    if dag:
        require(len(verified) == len(records), "存在无法从起点访问的状态")
    return root, count


def trace(doc, replies):
    """Follow the certified winning side and explicit or default defences."""
    check_proof(doc)
    dag = doc["format"] == "mint-gap-dag/1"
    node = doc["nodes"][doc["root"]] if dag else doc["tree"]
    board = restore(doc["position"])
    chosen = deque(replies)
    log = [f"M={board.limit} · 起始手顺 {board.moves}"]
    while not board.finished:
        options = {edge["move"]: edge for edge in node["edges"]}
        if node["outcome"] == "W":
            move = next(iter(options))
            role = "证书制胜手"
        elif chosen:
            move = chosen.popleft()
            require(move in options, f"防守 {move} 不合法，可选 {sorted(options)}")
            role = "指定防守"
        else:
            move = max(options)
            role = "自动防守（取最大合法数）"
        player = board.player
        board.play(move)
        log.append(f"第 {len(board.moves)} 手 · 玩家 {player} 选 {move} · {role}")
        if not board.finished:
            edge = options[move]
            node = doc["nodes"][edge["to"]] if dag else edge["next"]
    require(not chosen, "指定防守超过对局长度")
    return "\n".join(log + [describe(board)])


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def encoded(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def publish(path, payload, replace=False):
    """Prepare all bytes beside the target before atomically publishing them."""
    fd, temp = tempfile.mkstemp(prefix=".mint-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        if replace:
            os.replace(temp, path)
        else:
            try:
                os.link(temp, path)
            except FileExistsError as err:
                raise ValueError(f"文件已存在：{path}。请另选新路径，或用 --resume 续局。") from err
    finally:
        Path(temp).unlink(missing_ok=True)


class SaveSession:
    def __init__(self, path, board, original=None):
        self.path = Path(path)
        if original is None:
            original = encoded(board.record())
            publish(self.path, original)
        self.expected = original

    def commit(self, board):
        # Coordinate concurrent copies, and detect an already-committed turn.
        lock = self.path.with_name(self.path.name + ".mint-lock")
        try:
            lock.mkdir()
        except FileExistsError as err:
            raise ValueError(f"存档正被写入，稍后重试。锁目录 {lock}") from err
        try:
            require(self.path.read_bytes() == self.expected, "存档已改变，请重新载入棋谱")
            payload = encoded(board.record())
            publish(self.path, payload, replace=True)
            self.expected = payload
        finally:
            lock.rmdir()


def start_game(args):
    original = None
    if args.resume:
        source = Path(args.resume).resolve()
        raw = source.read_bytes()
        board = restore(json.loads(raw))
        if args.save and Path(args.save).resolve() == source:
            original = raw
    else:
        board = from_args(args)
    target = Path(args.save).absolute() if args.save else None
    if original is not None:
        target = source
    return board, SaveSession(target, board, original) if target else None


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
                move = int(cmd)
                if save:
                    candidate = restore(board.record())
                    candidate.play(move)
                    save.commit(candidate)
                    board = candidate
                else:
                    board.play(move)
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
            p.add_argument("--encoding", choices=("tree", "dag"), default="tree")
    for name in ("replay", "check"):
        cmds.add_parser(name).add_argument("file")
    line = cmds.add_parser("line", help="逐手执行已验证证明的实战分支")
    line.add_argument("file")
    line.add_argument("--replies", nargs="*", type=int, default=[])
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
    elif args.action == "line":
        print(trace(read_json(args.file), args.replies))
    elif args.action == "check":
        outcome, nodes = check_proof(read_json(args.file))
        print(f"证明通过。当前方 {outcome}，已核对 {nodes} 个局面节点。")
    elif args.action == "replay":
        replay(restore(read_json(args.file)))
    elif args.action == "play":
        play(*start_game(args))
    elif args.action == "proof":
        proof = make_proof(from_args(args), args.encoding)
        print("当前方胜负与已核对节点数", check_proof(proof))
        publish(Path(args.out), encoded(proof))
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
