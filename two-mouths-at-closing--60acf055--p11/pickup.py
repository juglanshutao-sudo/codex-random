"""Listen for a cue, locate the meeting, and rehearse the printed role from there."""
import argparse
import random
import re
import unicodedata

from rehearsal import ROOT, ROLES, ScoreError, compile_score, describe, load, part


def audible(text):
    return "".join(c for c in unicodedata.normalize("NFKC",text)
                   if not c.isspace() and not unicodedata.category(c).startswith("P"))


def locate(blocks, heard=None, number=None):
    if number is not None:
        key=number.strip().zfill(2)
        matches=[b for b in blocks if b.anchor["id"]==key]
    else:
        key=audible(heard or "")
        matches=[b for b in blocks if key and audible(b.anchor["call"])==key]
    if not matches:
        raise ScoreError("没有找到这个会合点。说「停」，由店报纸上的会合号，客复报同号；用 --number 重新进入。")
    if len(matches)>1:
        options="、".join(b.anchor["id"] for b in matches)
        raise ScoreError(f"同一提示词见于会合 {options}。请双方对号，再用 --number 选择。")
    return matches[0]


def after_join(blocks, chosen, role):
    index=blocks.index(chosen)
    if index==len(blocks)-1:
        return None
    return next(part(blocks[index+1],role))


def resume(blocks, chosen, role, through=False):
    """Keep printed beat labels alongside elapsed beats after a fresh pickup."""
    first=chosen.events[-3].beat
    start=blocks.index(chosen)
    active=blocks[start:] if through else [chosen]
    for block in active:
        for event in part(block,role):
            if event.beat>=first:
                yield event.beat-first+1,event


def pickup_text(book,blocks,chosen,role,through=False):
    output=[f'第{chosen.scene}场 {book["scenes"][chosen.scene-1]["title"]}  /  会合 {chosen.anchor["id"]}  /  {book["voices"][role]}',
            "店报会合号，客复报同号。该栏提示词重说的第一拍，就是下表的练习第 1 拍。",
            "练习拍  谱上拍  拍长  动作"]
    for local,e in resume(blocks,chosen,role,through):
        output.append(f'{local:03}     {e.beat:03}     {e.n:02}    {describe(e)}')
    next_event=after_join(blocks,chosen,role)
    if through or next_event is None:
        output.append("全剧收声。")
    else:
        output.append(f'接回分谱第 {next_event.beat:03} 拍 · {describe(next_event)} · {next_event.n} 拍。')
    return "\n".join(output)


def drill(book,blocks,role,seed):
    pool=[b for b in blocks if b.anchor["voice"]!=role]
    random.Random(seed).shuffle(pool)
    print(f'{book["voices"][role]}听令练习。请伙伴念出每个提示词。独练可默读。')
    print('答「会合号 齐读句」。键入 ? 看答案，随后重新作答。')
    for b in pool:
        expected=b.events[-1].text
        print(f'提示词　{b.anchor["call"]}')
        while True:
            try:
                answer=input('接句 > ').strip()
            except EOFError:
                return False
            if answer=="?":
                print(f'会合 {b.anchor["id"]}。吸一拍，再读「{expected}」')
                continue
            m=re.fullmatch(r'(\d+)\s+(.+)',answer)
            if m and m[1].zfill(2)==b.anchor["id"] and audible(m[2])==audible(expected):
                break
            print('还没接上。对照自己纸上的听令栏，再试同一句。')
        print(pickup_text(book,blocks,b,role))
    print(f'三场走完，共接回 {len(pool)} 次。')
    return True


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role",choices=ROLES,required=True)
    parser.add_argument("--variant",action="store_true")
    parser.add_argument("--score",default=ROOT/"score.json")
    parser.add_argument("--through",action="store_true",help="从提示词接到全剧结束")
    parser.add_argument("--seed",type=int,help="固定听令题序，方便复演")
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--heard",help="纸上实际提示词，标点可省")
    action.add_argument("--number",help="双方复报的会合号")
    action.add_argument("--drill",action="store_true",help="只抽该角色实际听到的提示")
    args=parser.parse_args()
    try:
        book=load(args.score)
        blocks=compile_score(book,args.variant)
        if args.drill:
            if not drill(book,blocks,args.role,args.seed):
                parser.exit(1,"练习中断，尚有提示未接回。\n")
        else:
            chosen=locate(blocks,args.heard,args.number)
            print(pickup_text(book,blocks,chosen,args.role,args.through))
    except ScoreError as error:
        parser.exit(2,str(error)+"\n")


if __name__=="__main__":
    main()
