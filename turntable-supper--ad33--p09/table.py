#!/usr/bin/env python3
"""Play, solve or replay a nine-course supper entirely offline."""
import argparse
import json
import sys
from pathlib import Path
from src.rewind import review
from src.supper import DISHES, NAMES, WELLS, SearchLimit, last_lights, meals, read_recipe, replay, solve, step, won

ROOT = Path(__file__).resolve().parent


def menu_path(value):
    return ROOT / 'recipes' / (value+'.json') if value in ('river','ferry') else Path(value)


def decode_moves(path, recipe):
    if not path:
        return []
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(raw, dict) or raw.get('menu_sha256') != recipe.digest:
        raise ValueError('局谱菜单指纹不符')
    moves = raw.get('moves')
    replay(recipe,moves)
    return moves


def record(path, recipe, moves):
    data = {'menu':recipe.title,'menu_sha256':recipe.digest,'moves':moves}
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def separate_output(output, originals):
    if not output:
        return
    target=Path(output)
    for source in originals:
        if source:
            path=Path(source)
            if target.resolve()==path.resolve() or (target.exists() and target.samefile(path)):
                raise ValueError('另存路径与原局谱或菜单重复')


def show_table(recipe, state):
    print(f'\n{recipe.title}　已用餐 {state.turn}/9 回　A 对准 {state.heading+1} 席')
    for seat, name in enumerate(NAMES):
        well = (seat-state.heading)%6
        item = state.platter[well]
        current = f'{item[0]}×{item[1]}' if item else '空'
        wish = '✓' if state.wishes_met & 1<<seat else '·'
        print(f'  {seat+1} {name}　{WELLS[well]} {current:<4}　碗里 {state.counts[seat]} 份　想吃 {recipe.wishes[seat]} {wish}')


def show_event(event):
    loaded = event['loaded']
    cook = f'{loaded[0]} 装{loaded[1]}×{loaded[2]}' if loaded else '满盘跳过上菜'
    served = '，'.join(f'{NAMES[seat-1]}从{well}夹{dish}' if dish else f'{NAMES[seat-1]}面前的{well}为空' for seat,well,dish in event['bites'])
    print(f"第{event['turn']}回　{cook}，转 {event['rotation']:+d}，A 对 {event['a_at_seat']} 席。{served}。")


def result(recipe, state, events):
    print('碗底账　'+'　'.join(f'{name}〔{b}〕' for name,b in zip(NAMES,meals(events))))
    if state.turn == 9:
        print('全桌达标' if won(state) else '本桌未齐')
        for i in range(6):
            reasons = []
            if state.counts[i] < 2:
                reasons.append(f'还差 {2-state.counts[i]} 份')
            if not state.wishes_met & 1<<i:
                reasons.append(f'没吃到{recipe.wishes[i]}')
            if reasons:
                last = last_lights(recipe)[i]
                deadline = f'末次亮席在第 {last} 回' if last else '本菜单从未亮席'
                print(NAMES[i]+'　'+'、'.join(reasons)+'。'+deadline+'。')


def paper_moves(recipe):
    print('把纸上的九行依次录入，每行两个整数「圈选菜号 转格」。三项全划填 0，逆转写负数。')
    moves = []
    state, _ = replay(recipe,moves)
    while state.turn < 9:
        print(f'纸面第 {state.turn+1} 回 › ', end='', flush=True)
        line = sys.stdin.readline()
        if not line:
            raise ValueError(f'仅录入 {len(moves)}/9 回，纸面局谱未录完')
        try:
            values = line.split()
            if len(values) != 2:
                raise ValueError('每行需要两个整数')
            move = tuple(map(int,values))
            state,_ = step(recipe,state,*move)
        except ValueError as err:
            print('请重录这一行。',err)
            continue
        moves.append(move)
    print()
    return moves


def describe_review(recipe,moves,budget):
    report = review(recipe,moves,budget)
    final,events = replay(recipe,moves)
    bowls = meals(events)
    print(f'这桌已记 {len(moves)}/9 回。复盘共检查 {report.nodes} 个搜索节点。')
    if report.outcome == 'won':
        print('原局已经全桌达标。')
        return report
    if report.outcome == 'unknown':
        print('节点预算已用完。在哪回失去胜机仍未知；可调高 --nodes 再查。')
        return report
    if report.outcome == 'initial_dead':
        print('从初盘起就无法让全桌达标，原局没有可替换的致败动作。')
        return report
    if report.outcome == 'open':
        print('保留已有动作仍可全桌达标。')
    else:
        turn = report.keep+1
        print(f'前 {report.keep} 回照旧，仍有胜路。第 {turn} 回落筷后，全桌已无胜解。')
        before,_ = replay(recipe,moves[:report.keep])
        show_table(recipe,before)
        print(f'原来的一手（菜号 {moves[turn-1][0]}）')
        show_event(events[turn-1])
        _,other_events = replay(recipe,report.witness)
        print(f'可救的一手（菜号 {report.witness[turn-1][0]}）')
        show_event(other_events[turn-1])
        if final.turn == 9:
            other_bowls = meals(other_events)
            for i,last in enumerate(last_lights(recipe)):
                if final.counts[i] < 2 or not final.wishes_met & 1<<i:
                    print(f'{NAMES[i]}的末次亮席是第 {last} 回，原碗〔{bowls[i]}〕，胜局碗〔{other_bowls[i]}〕。')
        print(f'纸面从初盘照抄前 {report.keep} 回，再试下一手。终端重玩可用 play 的 --after 原局谱 --through {report.keep}。')
    tail = report.witness[report.keep:]
    print('已验证的一条后续（回次／菜号／转格）')
    print('　'.join(f'{t:02d}/{c}/{r:+d}' for t,(c,r) in enumerate(tail,report.keep+1)))
    return report


def play(recipe, moves):
    state, events = replay(recipe,moves)
    deadlines = last_lights(recipe)
    while state.turn < 9:
        show_table(recipe,state)
        pair = recipe.lights[state.turn]
        print(f'第 {state.turn+1} 回亮席　'+ '、'.join(f'{i+1} {NAMES[i]}' + ('（末次）' if deadlines[i] == state.turn+1 else '') for i in pair))
        empty = None in state.platter
        if empty:
            print('上到 '+WELLS[state.platter.index(None)]+' 格　'+'　'.join(f'{i} {DISHES[d]}×{n}' for i,(d,n) in enumerate(recipe.offers[state.turn],1)))
        else:
            print('转盘已满，本回菜号填 0')
        print('输入「菜号 转格」例 1 -2。顺时针为正，0 原地。m 看余下菜序，q 收盘。', flush=True)
        line = sys.stdin.readline()
        if not line or line.strip().lower() == 'q':
            print('收盘，当前局谱共', len(moves), '步。')
            break
        if line.strip().lower() == 'm':
            print('余下菜序　（席位／候选 1、2、3）')
            for t in range(state.turn,9):
                guests = '、'.join(NAMES[i] + ('（末次）' if deadlines[i] == t+1 else '') for i in recipe.lights[t])
                dishes = '　'.join(f'{dish}×{n}' for dish,n in recipe.offers[t])
                print(f'{t+1:02d}　{guests}　{dishes}')
            continue
        try:
            values = line.split()
            if len(values) != 2:
                raise ValueError('请输入两个整数')
            choice, rotation = map(int,values)
            after, event = step(recipe,state,choice,rotation)
        except ValueError as err:
            print('本回尚未落筷。',err)
            continue
        moves.append([choice,rotation])
        events.append(event)
        state = after
        show_event(event)
    result(recipe,state,events)
    if state.turn == 9 and not won(state):
        print('输入 r 回看自己在哪一手还有胜机，回车收席。', flush=True)
        if sys.stdin.readline().strip().lower() == 'r':
            describe_review(recipe,moves,120000)
    return moves


def main(argv=None):
    p=argparse.ArgumentParser(description='转到你跟前 · 一个人照看六双筷子')
    sub=p.add_subparsers(dest='action',required=True)
    for key in ('play','solve','replay'):
        cmd=sub.add_parser(key,help={'play':'互动用餐','solve':'搜索一条全桌达标的转法','replay':'核对碗底账'}[key])
        cmd.add_argument('menu',help='river、ferry 或自定义菜单 JSON')
        if key=='replay':
            cmd.add_argument('record')
        else:
            cmd.add_argument('--after',metavar='局谱',help='从已有局谱继续')
            cmd.add_argument('--save',metavar='文件',help='把本局动作保存为 JSON')
        if key=='solve':
            cmd.add_argument('--nodes',type=int,default=120000,help='最大搜索节点')
        if key=='play':
            cmd.add_argument('--through',type=int,metavar='回合',help='只保留 --after 局谱的前几回，随后手动续玩')
    cmd=sub.add_parser('review',help='从自己的局谱找出仍可挽救的最后一手')
    cmd.add_argument('menu',help='river、ferry 或自定义菜单 JSON')
    source=cmd.add_mutually_exclusive_group(required=True)
    source.add_argument('record',nargs='?',help='自己的局谱 JSON')
    source.add_argument('--paper',action='store_true',help='按菜单逐行录入纸上的九手')
    cmd.add_argument('--nodes',type=int,default=120000,help='本次复盘的总搜索预算')
    cmd.add_argument('--save-win',metavar='文件',help='另存已验证的完整胜局')
    args=p.parse_args(argv)
    try:
        recipe=read_recipe(menu_path(args.menu))
        moves=decode_moves(getattr(args,'after',None) or getattr(args,'record',None),recipe)
        if args.action=='review':
            if args.nodes < 1:
                raise ValueError('复盘的总节点预算须为正整数')
            separate_output(args.save_win,(menu_path(args.menu),args.record))
            if args.paper:
                moves=paper_moves(recipe)
            report=describe_review(recipe,moves,args.nodes)
            if report.witness is not None and args.save_win:
                record(args.save_win,recipe,report.witness)
            return 3 if report.outcome=='unknown' else 0
        if args.action=='play':
            if args.through is not None:
                if not args.after or not 0 <= args.through <= len(moves):
                    raise ValueError('--through 须配合已有局谱，且回合在该局谱范围内')
                separate_output(args.save,(args.after,menu_path(args.menu)))
                moves=moves[:args.through]
            moves=play(recipe,moves)
        else:
            if args.action=='solve':
                if args.nodes < 1:
                    raise ValueError('节点预算须为正')
                state,_=replay(recipe,moves)
                suffix, stats=solve(recipe,state,args.nodes)
                print(f"检索 {stats['visited']} 个节点")
                if suffix is None:
                    print('从当前局面无法全桌达标。')
                    return 1
                moves += suffix
            state, events=replay(recipe,moves)
            for event in events:
                show_event(event)
            show_table(recipe,state)
            result(recipe,state,events)
        if getattr(args,'save',None):
            record(args.save,recipe,moves)
        return 0
    except SearchLimit as err:
        print(err,file=sys.stderr)
        return 3
    except (OSError,ValueError,UnicodeError) as err:
        print('无法开席。',err,file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
