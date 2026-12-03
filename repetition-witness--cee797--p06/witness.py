#!/usr/bin/env python3
"""Report auditable repetition witnesses in a single standard-chess PGN."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import chess


HEADER = r'\[\s*(?P<name>[A-Za-z0-9_]+)\s+"(?P<value>(?:[^"\\\n]|\\["\\])*)"\s*\]'
TOKEN = re.compile(
    r'(?P<space>\s+)|(?P<comment>\{[^}]*\}|;[^\n]*|^%[^\n]*)|'
    + HEADER + r'|(?P<open>\()|(?P<close>\))|(?P<nag>\$[0-9]+)|'
    r'(?P<number>\d+\.(?:\.\.)?)|(?P<word>[^\s\[\]{}();$]+)', re.MULTILINE)
RESULTS = {"*", "1-0", "0-1", "1/2-1/2"}
MESSAGES = {
    "unproven": "片段内未见三次",
    "threefold": "已达三次，可据该局面申和",
    "fivefold": "第五次出现，自动和棋",
    "ended": "已到规则终局",
}


def read_pgn(source):
    """Tokenize all input; only mainline moves enter history."""
    headers, moves = {}, []
    result = None
    pos = depth = 0
    while pos < len(source):
        token = TOKEN.match(source, pos)
        line = source.count("\n", 0, pos) + 1 if not token else None
        if not token:
            raise ValueError(f"第 {line} 行存在不完整注释、标签或无效字符")
        pos = token.end()
        kind = token.lastgroup
        if kind in ("space", "comment"):
            continue
        if token["name"]:
            if moves or result or depth:
                raise ValueError("请输入单局 PGN，标签应在着法之前")
            name = token["name"]
            if name in headers:
                raise ValueError(f"重复标签 {name}")
            headers[name] = re.sub(r'\\(["\\])', r'\1', token["value"])
        elif result:
            raise ValueError("结束标记后仍有棋谱内容，请只提供一局")
        elif kind == "open":
            if not moves:
                raise ValueError("变例缺少前置主线着法")
            depth += 1
        elif kind == "close":
            if not depth:
                raise ValueError("变例右括号不配对")
            depth -= 1
        elif depth or kind in ("nag", "number"):
            continue
        else:
            word = token.group()
            if word in RESULTS:
                result = word
            elif word not in ("!", "?", "!!", "??", "!?", "?!"):
                moves.append(word.rstrip("!?"))
    if depth:
        raise ValueError("变例括号未闭合")
    if not (headers or moves or result):
        raise ValueError("棋谱为空")
    if headers.get("Result", "*") not in RESULTS:
        raise ValueError("无效的 Result 标签")
    if result and headers.get("Result", result) != result:
        raise ValueError("结束标记与 Result 标签不一致")
    return headers, moves, result or headers.get("Result", "*")


def initial_board(headers):
    if headers.get("Variant", "Standard").lower() not in {"standard", "chess", "normal"}:
        raise ValueError("仅支持标准国际象棋")
    setup = headers.get("SetUp")
    if setup not in (None, "0", "1") or (setup == "1" and "FEN" not in headers) or (setup == "0" and "FEN" in headers):
        raise ValueError("SetUp 与 FEN 标签不一致")
    fen = headers.get("FEN", chess.STARTING_FEN)
    fields = fen.split()
    if len(fields) != 6:
        raise ValueError("FEN 需要六个字段")
    if not re.fullmatch(r"[0-9]+", fields[5]) or int(fields[5]) < 1:
        raise ValueError("FEN 全回合号必须是大于等于 1 的十进制整数")
    board = chess.Board(fen)
    if not board.is_valid():
        raise ValueError(f"非法起始局面，状态 {board.status().name}")
    return board


def legal_move(board, token):
    move = board.parse_san(token)
    if not move:
        raise ValueError("空着不属于标准棋合法着法")
    canonical = board.san(move)
    if token.replace("0-0", "O-O").replace("O-O-0", "O-O-O") != canonical:
        raise ValueError(f"非标准 SAN，当前局面的规范写法为 {canonical}")
    return move


def key(board):
    """FIDE position identity excludes move counters and non-capturable ep targets."""
    return " ".join(board.fen(en_passant="legal").split()[:4])


def snapshot(board, ply, move_label):
    return {"ply": ply, "game_ply": board.ply(), "after": move_label,
            "to_move": "白" if board.turn else "黑", "fen": board.fen(en_passant="fen")}


def terminal(board, count):
    if board.is_checkmate():
        return "将死"
    if board.is_stalemate():
        return "逼和"
    if board.is_insufficient_material():
        return "子力不足"
    if count >= 5:
        return "五次重复"
    if board.is_seventyfive_moves():
        return "七十五回合规则"
    return None


def status(count, ending):
    if ending == "五次重复":
        return "fivefold"
    if ending:
        return "ended"
    return "threefold" if count >= 3 else "unproven"


def labeled_move(board, move):
    dots = "." if board.turn else "..."
    return f"{board.fullmove_number}{dots}{board.san(move)}"


def proposal(board, move, seen, ply, only_qualifying=False):
    label = labeled_move(board, move)
    claimant = "白" if board.turn else "黑"
    board.push(move)
    try:
        target = key(board)
        prior = seen.get(target, [])
        if only_qualifying and len(prior) < 2:
            return None
        return {"move": label, "claimant": claimant, "qualifies": len(prior) >= 2,
                "position_key": target, "prior_witnesses": prior, "count_if_played": len(prior) + 1,
                "hypothetical": snapshot(board, ply+1, label)}
    finally:
        board.pop()


def audit(source, at=None, intended=None, candidates=False):
    headers, moves, result = read_pgn(source)
    board = initial_board(headers)
    first_game_ply = board.ply()
    custom = "FEN" in headers and board.fen(en_passant="fen") != chess.STARTING_FEN
    stop = len(moves) if at is None else at
    if not 0 <= stop <= len(moves):
        raise ValueError(f"--at 的范围为 0 至 {len(moves)}")
    seen = defaultdict(list)
    events = []
    label = "片段起点" if custom else "标准起点"
    for ply in range(stop + 1):
        position = key(board)
        state = snapshot(board, ply, label)
        hits = seen[position]
        hits.append(state)
        ending = terminal(board, len(hits))
        current = status(len(hits), ending)
        if len(hits) >= 3:
            events.append({"status": current, "position_key": position, "witnesses": list(hits)})
        if ply == stop:
            break
        if ending:
            raise ValueError(f"半回合 {ply} 已因{ending}终局，其后仍有实战着法")
        try:
            move = legal_move(board, moves[ply])
        except ValueError as exc:
            raise ValueError(f"片段半回合 {ply+1} 着法 {moves[ply]!r} 无效 ({exc})") from exc
        label = labeled_move(board, move)
        board.push(move)
    history = {"custom_start": custom, "prior_history_unknown": custom,
               "first_game_ply": first_game_ply, "through_ply": stop, "mainline_length": len(moves)}
    report = {"players": [headers.get("White", "?"), headers.get("Black", "?")],
              "recorded_result": result, "history": history, "events": events,
              "current": {"status": current, "ending": ending, "position_key": position, "witnesses": hits}}
    if intended:
        if ending:
            raise ValueError(f"半回合 {stop} 已因{ending}终局，不能拟走")
        move = legal_move(board, intended)
        report["intended"] = proposal(board, move, seen, stop)
    if candidates:
        matches = []
        inspected = 0
        if not ending:
            for move in list(board.legal_moves):
                inspected += 1
                option = proposal(board, move, seen, stop, only_qualifying=True)
                if option:
                    matches.append(option)
        report["candidates"] = {"claimant": state["to_move"], "legal_moves_checked": inspected,
                                "terminal_reason": ending, "matches": sorted(matches, key=lambda item: item["move"])}
    return report


def rows(states):
    for s in states:
        yield f"    #{s['ply']}（全谱 {s['game_ply']}） {s['after']}  |  {s['fen']}"


def text_report(report):
    h = report["history"]
    c = report["current"]
    lines = [f"{' — '.join(report['players'])}    棋谱结果 {report['recorded_result']}",
             f"复核至片段半回合 {h['through_ply']} / {h['mainline_length']}；见证 FEN 保留原始过路兵目标与计数器。"]
    if h["prior_history_unknown"]:
        lines.append(f"自定义起点对应全谱半回合 {h['first_game_ply']}；此前历史未提供，出现次数是已见下限。")
    lines.append(f"当前局面 · {MESSAGES[c['status']]} · {len(c['witnesses'])} 次 · 轮到{c['witnesses'][-1]['to_move']}方")
    if c["ending"]:
        lines.append("终局条件 · " + c["ending"])
    lines.extend(rows(c["witnesses"]))
    for e in report["events"]:
        w = e["witnesses"]
        lines.append(f"实战 #{w[-1]['ply']} {w[-1]['after']} · {MESSAGES[e['status']]} · {len(w)} 次")
        if w != c["witnesses"]:
            lines.extend(rows(w))
    if "intended" in report:
        i = report["intended"]
        verdict = "可就拟走着申和" if i["qualifies"] else "已见历史不足以支持申和"
        lines.append(f"拟走 {i['move']} · {i['claimant']}方{verdict} · 先前 {len(i['prior_witnesses'])} 次")
        lines.extend(rows(i["prior_witnesses"]))
        lines.append("  假设落子后的局面（未计入实战）")
        lines.extend(rows([i["hypothetical"]]))
    if "candidates" in report:
        survey = report["candidates"]
        if survey["terminal_reason"]:
            lines.append(f"拟走候选 · 已因{survey['terminal_reason']}终局，无待走着法")
        else:
            lines.append(f"拟走候选 · {survey['claimant']}方 · 检查 {survey['legal_moves_checked']} 个合法着，"
                         f"已见历史支持 {len(survey['matches'])} 个申和候选")
            for option in survey["matches"]:
                lines.append(f"  {option['move']} · 若落子将达第 {option['count_if_played']} 次，"
                             f"现有 {len(option['prior_witnesses'])} 份见证")
                lines.extend(rows(option["prior_witnesses"]))
                lines.append("  假设落子后的局面（未计入实战）")
                lines.extend(rows([option["hypothetical"]]))
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="重放标准棋 PGN，提取三次、五次及拟走重复局面的逐着见证。")
    p.add_argument("pgn", help="单局 UTF-8 PGN 文件，- 代表标准输入")
    p.add_argument("--at", type=int, help="检查至指定片段半回合，0 为输入起点")
    p.add_argument("--try", dest="intended", metavar="SAN", help="核查轮走方拟走的一步标准 SAN")
    p.add_argument("--candidates", action="store_true", help="逐一检查当前所有合法着，列出有两次以上先例的拟走着")
    p.add_argument("--json", action="store_true", help="输出 UTF-8 JSON")
    args = p.parse_args()
    try:
        data = sys.stdin.buffer.read() if args.pgn == "-" else Path(args.pgn).read_bytes()
        source = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        report = audit(source, args.at, args.intended, args.candidates)
    except (OSError, ValueError) as exc:
        p.exit(2, f"输入错误 · {exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else text_report(report))


if __name__ == "__main__":
    main()
