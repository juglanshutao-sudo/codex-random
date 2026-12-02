"""Encore Line: deterministic solo theatre for paper or terminal."""
import argparse
import json
import sys
from pathlib import Path
from roster import BILLS, CAST, VOICE

DEFEATS = {'B': 'D', 'D': 'R', 'R': 'B'}

def voice(card):
    singer, experienced = card
    return CAST[singer].encore if experienced else CAST[singer].opening

def duel(board, pair):
    names = ''.join(p for p, _ in board)
    start = names.find(pair)
    if len(pair) != 2 or start < 0:
        raise ValueError(f'{pair!r} 不是当前从左到右的邻对。当前队列 {names}')
    left, right = board[start:start+2]
    a, b = voice(left), voice(right)
    winner = left if a == b or DEFEATS[a] == b else right
    survivor = (winner[0], True)
    after = board[:start] + [survivor] + board[start+2:]
    event = dict(pair=pair, voices=a+b, winner=winner[0], next_voice=voice(survivor),
                 first_win=not winner[1], board=''.join(p for p,_ in after))
    return after, event

def replay(order, moves):
    if not 2 <= len(order) <= len(CAST) or len(set(order)) != len(order) or set(order)-CAST.keys():
        raise ValueError('队列须有 2 至 8 个互异的 A–H 编号。')
    board = [(p, False) for p in order]
    events = []
    for move in moves:
        board, event = duel(board, move)
        events.append(event)
    return board, events

def evaluate(order, solo, duet, moves):
    board, events = replay(order, moves)
    met = duet is None or any(set(e['pair'])==set(duet) for e in events)
    win = len(board)==1 and board[0][0]==solo and met
    result = 'win' if win else 'loss' if len(board)==1 else 'in_progress'
    return dict(board=board, events=events, duet_met=met, result=result)

def paths(board, path=()):
    if len(board)==1:
        yield board[0][0], path
        return
    for left, right in zip(board,board[1:]):
        pair = left[0]+right[0]
        next_board, _ = duel(board,pair)
        yield from paths(next_board,path+(pair,))

def winning_paths(bill, moves=()):
    board, _ = replay(bill.order,moves)
    for winner, rest in paths(board):
        whole = tuple(moves)+rest
        if winner == bill.solo and (not bill.duet or bill.duet in whole or bill.duet[::-1] in whole):
            yield rest

def diagnose(bill, moves):
    """Find the earliest lost prefix; compare every next legal move at its parent."""
    actual = evaluate(bill.order, bill.solo, bill.duet, moves)
    viable = list(winning_paths(bill))
    prefix = []
    failed_turn = None
    chosen = None
    for turn, move in enumerate(moves, 1):
        matching = [path for path in viable if path[turn-1] == move]
        if not matching:
            failed_turn, chosen = turn, move
            break
        viable = matching
        prefix.append(move)

    state = evaluate(bill.order, bill.solo, bill.duet, prefix)
    options = {}
    if len(state['board']) > 1:
        for winner, rest in paths(state['board']):
            solo = winner == bill.solo
            met = state['duet_met'] or any(set(pair) == set(bill.duet) for pair in rest)
            totals = options.setdefault(rest[0], dict(total=0, solo=0, duet=0, wins=0))
            totals['total'] += 1
            totals['solo'] += int(solo)
            totals['duet'] += int(met)
            totals['wins'] += int(solo and met)
    return dict(failed_turn=failed_turn, chosen=chosen, prefix=prefix, options=options,
                result=actual['result'], board=state['board'])

def explain(bill, moves):
    info = diagnose(bill, moves)
    print(f"{bill.title}   终曲 {bill.solo}   指定合奏 {bill.duet or '无'}")
    if info['result'] == 'win':
        print('这份演出记录完成了全部约定。')
        return info
    if info['failed_turn']:
        print(f"第 {info['failed_turn']} 拍首次失去全部可胜后续：所选邻对 {info['chosen']}。")
        stats = info['options'][info['chosen']]
        detail = f"独奏条件满足 {stats['solo']} 种"
        if bill.duet:
            detail += f"，搭档条件满足 {stats['duet']} 种"
        print(f"选后共有 {stats['total']} 种后续时序，{detail}，节目单达成 0 种。")
    else:
        print('已记录的每一步都保留了达成节目单的机会。')
    print('回到队列  '+'  '.join(p+'·'+VOICE[voice((p,seen))] for p,seen in info['board']))
    print('下一对    可胜后续 / 全部后续（按逐拍时序计）')
    ordered = sorted(info['options'].items(),key=lambda item: -item[1]['wins'])
    maximum = ordered[0][1]['wins']
    for pair, counts in ordered:
        note = '  保留最多' if counts['wins'] == maximum else ''
        if pair == info['chosen']:
            note += '  原选择'
        print(f"  {pair}       {counts['wins']} / {counts['total']}{note}")
    return info

def show(bill, moves):
    state = evaluate(bill.order,bill.solo,bill.duet,moves)
    print(f'{bill.title}  |  终曲 {bill.solo}  |  指定合奏 {bill.duet or "无"}')
    for i, e in enumerate(state['events'],1):
        a,b = e['voices']
        print(f"{i}. {e['pair']}   {VOICE[a]} / {VOICE[b]} → {e['winner']} 留场，返场音色 {VOICE[e['next_voice']]}   [{e['board']}]")
    print('台上  '+'  '.join(p+'·'+VOICE[voice((p,seen))] for p,seen in state['board']))
    if bill.duet:
        print('指定合奏  '+('已完成' if state['duet_met'] else '未完成'))
    print({'win':'谢幕成功','loss':'节目单未达成','in_progress':'演出进行中'}[state['result']])
    return state

def write_log(path, bill_id, moves, *, exclusive=False):
    data = {'format':'encore-line/1','bill':bill_id,'moves':list(moves)}
    with Path(path).open('x' if exclusive else 'w', encoding='utf-8') as file:
        file.write(json.dumps(data,indent=2)+'\n')

def read_log(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(data,dict) or data.get('format')!='encore-line/1':
        raise ValueError('无法识别的复盘文件。')
    bid, moves = data.get('bill'),data.get('moves')
    if not isinstance(bid,str) or bid not in BILLS or not isinstance(moves,list) or not all(isinstance(x,str) for x in moves):
        raise ValueError('复盘中的节目编号或动作列表无效。')
    replay(BILLS[bid].order,moves)
    return bid,moves

def play(bid,moves):
    bill = BILLS[bid]
    while True:
        state = show(bill,moves)
        print('输入相邻编号如 AB，或 hint、undo、save 文件名、quit。')
        try:
            command = input('> ').strip()
        except EOFError:
            return
        if command=='quit':
            return
        if command=='undo':
            if moves:
                moves.pop()
            continue
        if command=='hint':
            path = next(winning_paths(bill,moves),None)
            print('可尝试 '+path[0] if path else '已成功' if path==() else '当前分支无法达成节目单，可撤回一步。')
            continue
        try:
            if command.startswith('save '):
                write_log(command[5:].strip(),bid,moves)
                print('已保存')
            else:
                token=command.upper()
                duel(state['board'],token)
                moves.append(token)
        except (ValueError,OSError) as e:
            print(e)

def main():
    parser = argparse.ArgumentParser(description='邻声终曲 · 纸牌复盘与终端演出')
    sub = parser.add_subparsers(dest='cmd',required=True)
    sub.add_parser('list')
    p=sub.add_parser('play')
    p.add_argument('bill',choices=BILLS)
    p=sub.add_parser('check')
    p.add_argument('bill',choices=BILLS)
    p.add_argument('moves',nargs='*')
    p.add_argument('--save')
    p=sub.add_parser('replay')
    p.add_argument('file')
    p.add_argument('--continue-play',action='store_true')
    p=sub.add_parser('coach', help='诊断存档中首次失去胜机的一拍')
    p.add_argument('file')
    p.add_argument('--retry', metavar='NEW_FILE', help='另存可继续演出的复练起点')
    args=parser.parse_args()
    if args.cmd=='list':
        for bid,bill in BILLS.items():
            print(bid,bill.title,bill.order,'终曲',bill.solo,'搭档',bill.duet or '无')
        return
    if args.cmd=='play':
        play(args.bill,[])
    elif args.cmd=='coach':
        bid,moves = read_log(args.file)
        info = explain(BILLS[bid],moves)
        if args.retry:
            if info['result'] == 'win':
                raise ValueError('这份记录已获胜，没有需要恢复的复练起点。')
            write_log(args.retry,bid,info['prefix'],exclusive=True)
            print(f'复练起点已保存至 {args.retry}，保留 {len(info["prefix"])} 拍。')
    elif args.cmd=='replay':
        bid,moves=read_log(args.file)
        if args.continue_play:
            play(bid,moves)
        else:
            show(BILLS[bid],moves)
    else:
        moves=[m.upper() for m in args.moves]
        show(BILLS[args.bill],moves)
        if args.save:
            write_log(args.save,args.bill,moves)

if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError) as e:
        print(e,file=sys.stderr)
        sys.exit(2)
