"""Three reproducible Kayles coaching positions."""
import random
from engine import apply, grundy, moves, strips, value


def lessons(seed):
    rng = random.Random(seed)
    odd = rng.choice((5,7,9,11))
    # All three even lengths have a unique winning move, the central double.
    even = rng.choice((4,8,12))
    pair = rng.choice((2,5,7))
    lengths = [4, pair, pair]
    rng.shuffle(lengths)
    return [
        ("单钉镜轴", "取一枚，使余下两列一样长。", "X"*odd, "mirror"),
        ("两钉开缝", "一次拿走相邻两枚；寻找能交出对称残局的切口。", "X"*even, "double"),
        ("三列拆桥", "已有两列可以互相抵消。拆开另一列，使全局归零。", ".".join("X"*n for n in lengths), "bridge")
    ]


def drill(seed):
    print(f"训练种子 {seed}。输入「起点 数量」，hint 显示一解，quit 结束。")
    completed = 0
    unaided = 0
    for title, task, state, kind in lessons(seed):
        print(f"\n{title}  {state}\n{task}")
        print("竖立区间  " + "  ".join(f"{s}–{s+n-1}" for s,n in strips(state)))
        assisted = False
        wins = [(s,c) for s,c,v in moves(state) if v==0]
        if kind == "bridge":
            target = next(start+1 for start, length in strips(state) if length == 4)
        while True:
            try:
                line = input("> ").strip()
            except EOFError:
                line = "quit"
            if line == "quit":
                print(f"完成 {completed}/3，首次独立解出 {unaided} 题。")
                return
            if line == "hint":
                assisted = True
                # The first puzzle explicitly asks for equal physical lengths.
                if kind == "mirror":
                    print(f"试 {len(state)//2+1} 1")
                elif kind == "bridge":
                    print("试", target, 2)
                else:
                    print("试", *wins[0])
                continue
            try:
                start,count = map(int,line.split())
                after = apply(state,start,count)
            except ValueError:
                print("请选择仍竖立的一钉或两枚相邻钉。")
                continue
            segments = [n for _,n in strips(after)]
            if value(after):
                assisted = True
                s,c,_ = next(move for move in moves(after) if move[2]==0)
                print(f"留下 {after}；对手能取 {s} 起 {c} 钉 → {apply(after,s,c)}，异或归零。重试。")
            elif kind == "mirror" and (count!=1 or segments != [len(state)//2]*2):
                assisted = True
                print("这是胜着。再找出按列长镜像的单钉着。")
            elif kind == "bridge" and (start,count) != (target,2):
                assisted = True
                print("这是胜着。练习要求保留两列等长钉，拆开剩下的四钉列。")
            else:
                terms = " ⊕ ".join(f"G({n})={grundy(n)}" for n in segments)
                print(f"{after}   {terms} → 0")
                completed += 1
                unaided += int(not assisted)
                break
    print(f"完成 {completed}/3，首次独立解出 {unaided} 题。")
