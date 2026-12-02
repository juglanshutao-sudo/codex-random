#!/usr/bin/env python3
"""Play, solve or replay a nine-course supper entirely offline."""
import argparse
import json
import sys
from pathlib import Path
from src.supper import DISHES, NAMES, WELLS, SearchLimit, meals, read_recipe, replay, solve, step, won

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
                print(NAMES[i]+'　'+'、'.join(reasons))


def play(recipe, moves):
    state, events = replay(recipe,moves)
    while state.turn < 9:
        show_table(recipe,state)
        pair = recipe.lights[state.turn]
        print(f'第 {state.turn+1} 回亮席　'+ '、'.join(f'{i+1} {NAMES[i]}' for i in pair))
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
                guests = '、'.join(NAMES[i] for i in recipe.lights[t])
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
    args=p.parse_args(argv)
    try:
        recipe=read_recipe(menu_path(args.menu))
        moves=decode_moves(getattr(args,'after',None) or getattr(args,'record',None),recipe)
        if args.action=='play':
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
