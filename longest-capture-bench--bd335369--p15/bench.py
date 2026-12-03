"""List international draughts moves, judge a proposed route, or replay a record."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from draughts import BudgetExceeded, DEFAULT_LIMIT, Position, adjudicate, enumerate_moves

from score import resolve_score

FORMAT = 'fmjd-capture-bench/1'


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate JSON field')
    return obj


def load(path):
    raw = sys.stdin.read() if path == '-' else Path(path).read_text(encoding='utf-8')
    return json.loads(raw, object_pairs_hook=unique_keys)


def decode(data, limit, *, archive_required=False):
    if isinstance(data, dict) and 'format' in data:
        if set(data) != {'format', 'initial', 'moves'} or data['format'] != FORMAT:
            raise ValueError('unknown record format or unexpected fields')
        if not isinstance(data['moves'], list):
            raise ValueError('moves must be an array of full paths')
        pos = Position.read(data['initial'])
        turns = []
        for i, path in enumerate(data['moves'], 1):
            try:
                verdict = adjudicate(pos, path, limit)
            except ValueError as exc:
                raise ValueError(f'record ply {i}: {exc}') from exc
            if verdict['status'] != 'accepted':
                raise ValueError(f"record ply {i}: {verdict['reason']}")
            turns.append(verdict)
            pos = Position.read(verdict['after'])
        return pos, data, turns
    if archive_required:
        raise ValueError('replay expects a record with format, initial, moves')
    pos = Position.read(data)
    return pos, {'format': FORMAT, 'initial': pos.data(), 'moves': []}, []


def save_new(path, record):
    target = Path(path)
    # Link only a fully written tempfile and never replace an existing record.
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        os.link(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def notation(move):
    separator = 'x' if move['victims'] else '-'
    return separator.join(map(str, move['path']))


def print_move(move):
    victims = ', '.join(map(str, move['victims'])) or '—'
    print(f"  {notation(move)}   吃子格 {victims}")


def print_board(rows):
    for index, line in enumerate(rows):
        print(f'  {index*5+1:2d}–{index*5+5:2d}  {line}')


def show_turn(turn):
    print_move(turn['move'])
    for i, frame in enumerate(turn['frames'], 1):
        print(f"  第 {i} 段  {frame['from']} → {frame['to']}  "
              f"待移除 {frame['pending_removal']}")
        print_board(frame['rows'])
    print(f"  整手结算  升王 {'是' if turn['promoted'] else '否'}  "
          f"下一方 {turn['after']['turn']}")
    print_board(turn['after']['rows'])


REASONS = {
    'no_legal_move': '该方已无合法着法',
    'wrong_origin': '起点没有行棋方的棋子',
    'capture_required': '有吃必吃，不能平走',
    'after_quiet_move': '第一段平走已完成整手，多出的落点无法继续',
    'illegal_hop': '该段无法按所给落点跳吃',
    'must_continue': '该线路还可继续跳吃',
    'short_capture': '该线路已走完，但全盘有更长的吃子线路',
}


def display(data):
    status = data['status']
    if status in {'error', 'incomplete'}:
        print(f"{status}  {data['message']}")
    elif status == 'listed':
        print(f"行棋方 {data['position']['turn']}  最多吃 {data['maximum']}  "
              f"合法着法 {len(data['moves'])}  搜索节点 {data['nodes']}")
        print_board(data['position']['rows'])
        for move in data['moves']:
            print_move(move)
    elif status == 'rejected':
        print(f"拒绝  {REASONS[data['reason']]}  全盘最多吃 {data['maximum']}")
        if 'captured' in data:
            print(f"  已跳吃 {data['captured']}")
        if 'step' in data:
            print(f"  首个无效段 {data['step']}")
        if 'legal_jump_landings' in data:
            print(f"  当前可跳落点 {data['legal_jump_landings']}")
        for prefix in data['prefixes']:
            route = '→'.join(map(str, prefix['prefix']))
            print(f"  前缀 {route}  可接纳完整路线 {prefix['completions']}"
                  f"  后续落点 {prefix['next_landings']}")
        if data['witness']:
            print('  合法完整见证')
            print_move(data['witness'])
    elif status == 'accepted':
        print(f"接纳  全盘最多吃 {data['maximum']}")
        show_turn(data)
        if 'saved' in data:
            print(f"存档  {data['saved']}")
    elif status in {'score_verified', 'score_rejected'}:
        print(f"已还原 {len(data['resolved'])} 手")
        for item in data['resolved']:
            print(f"第 {item['ply']} 手  {item['turn']}  原谱 {item['token']}")
            print_move(item['move'])
        if status == 'score_verified':
            print(f"核验通过  下一方 {data['after']['turn']}")
            if 'saved' in data:
                print(f"存档  {data['saved']}")
        else:
            point = data['at']
            print(f"停在第 {point['line']} 行、第 {point['ply']} 手  原谱 {point['token']}")
            if data['reason'] == 'ambiguous':
                print('起止格对应多条完整路线，请用其中一条的全部落点替换原记法')
                alternatives = data['candidates']
            else:
                print('没有对应的合法路线。本局面完整着法')
                alternatives = data['legal_moves']
            for move in alternatives:
                print_move(move)
    elif status == 'replayed':
        print(f"重演通过  共 {data['plies']} 手")
        for item in data['turns']:
            print(f"第 {item['ply']} 手")
            show_turn(item['turn'])
        if not data['turns']:
            print_board(data['after']['rows'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name, help_text in [('list', '列出所有合法着法'), ('judge', '裁定指定完整路径'),
                            ('replay', '复演并检查整个存档'), ('score', '从数字棋谱还原完整路线')]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument('input', help='JSON 棋面或存档；- 表示标准输入')
        cmd.add_argument('--limit', type=int, default=DEFAULT_LIMIT, help='每手搜索节点上限')
        cmd.add_argument('--json', action='store_true', help='输出结构化结果')
        if name == 'judge':
            cmd.add_argument('path', type=int, nargs='+', help='依次给出起点及每个落点')
        if name == 'score':
            cmd.add_argument('score_file', help='数字棋谱文本，- 表示标准输入')
        if name in {'judge', 'score'}:
            cmd.add_argument('--save', metavar='FILE', help='把接纳的走法追加到新存档')
        if name == 'replay':
            cmd.add_argument('--ply', type=int, help='只显示指定手，仍验证整份存档')
    args = parser.parse_args(argv)
    code = 0
    try:
        if args.limit < 1:
            raise ValueError('--limit must be positive')
        if args.command == 'score' and args.input == args.score_file == '-':
            raise ValueError('position and score cannot both read standard input')
        pos, record, history = decode(load(args.input), args.limit,
                                      archive_required=args.command == 'replay')
        if args.command == 'list':
            ruled = enumerate_moves(pos, args.limit)
            answer = {'status': 'listed', 'position': pos.data(), 'maximum': ruled.maximum,
                      'nodes': ruled.visited, 'moves': [m.data() for m in ruled.legal]}
        elif args.command == 'judge':
            answer = adjudicate(pos, args.path, args.limit)
            if answer['status'] == 'rejected':
                code = 1
            elif args.save:
                record['moves'].append(args.path)
                save_new(args.save, record)
                answer['saved'] = args.save
        elif args.command == 'score':
            score_text = (sys.stdin.read() if args.score_file == '-' else
                          Path(args.score_file).read_text(encoding='utf-8'))
            answer = resolve_score(pos, score_text, len(history), record['initial']['turn'], args.limit)
            if answer['status'] != 'score_verified':
                code = 1
            elif args.save:
                record['moves'].extend(item['move']['path'] for item in answer['resolved'])
                save_new(args.save, record)
                answer['saved'] = args.save
        else:
            if args.ply is not None and not 1 <= args.ply <= len(history):
                raise ValueError('--ply outside record')
            answer = {'status': 'replayed', 'plies': len(history), 'after': pos.data(),
                      'turns': [{'ply': i, 'turn': turn} for i, turn in enumerate(history, 1)
                                if args.ply is None or args.ply == i]}
    except BudgetExceeded as exc:
        code, answer = 3, {'status': 'incomplete', 'limit': exc.limit, 'message': str(exc)}
    except (ValueError, OSError) as exc:
        code, answer = 2, {'status': 'error', 'message': str(exc)}
    if args.json:
        print(json.dumps(answer, ensure_ascii=False, indent=2))
    else:
        display(answer)
    return code


if __name__ == '__main__':
    sys.exit(main())
