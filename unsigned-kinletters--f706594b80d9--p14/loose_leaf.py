"""V2's damaged postscript, retained as an independently playable bonus."""
from kin import ATLAS, Family, tree

CLUES = [
    (["迁灯"], "layer", "aru", "你曾在水边为我留过一盏灯。"),
    (["絮平","织苇"], "personal", "nov", "纸被泡开，笔迹只可能是两人中的一位。"),
    (["淡桥"], "house", "var", "回渡口时，帮我把这张老船票带回来。")
]
# The original nine-person register on this loose leaf predates the joined parcel.
ROWS = [row for row in ATLAS["chapters"][-1]["family"] if row[0]!="归沚"]


def play():
    f=Family(ROWS)
    print("旧信别页 ／ 水渍里的落款\n三条笔迹都写给同一人。第二处的写信人姓名洇开，恰有一人写了它。")
    print("\n".join(tree(ROWS)))
    print("词簿　aru 指高辈。nov 指较幼的同辈。var 指既非直系又不同亲长的亲属。")
    for writers,_,word,prose in CLUES:
        print(f"{' 或 '.join(writers)} → 收件人　{word}　{prose}")
    while True:
        try:
            name=input("填写姓名，Q 离开 › ").strip()
        except (EOFError,KeyboardInterrupt):
            return
        if name.lower()=="q":
            return
        if name not in f.parent:
            print("请从九人生年簿选一个姓名。")
            continue
        for writers,rule,term,_ in CLUES:
            if not any(f.word(w,name,rule)==term for w in writers):
                desc="、".join(f"{w}会写 {f.word(w,name,rule) or '不适用'}" for w in writers)
                print(f"退回。若收件人是{name}，{desc}；这条笔迹留下 {term}。")
                break
        else:
            writer=next(w for w in CLUES[1][0] if f.word(w,name,'personal')=='nov')
            print(f"别页妥投 · {name}。中间的笔迹来自{writer}。")
            return name


if __name__=="__main__":
    play()
