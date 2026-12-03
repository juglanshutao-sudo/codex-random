#!/usr/bin/env python3
"""Play in a UTF-8 terminal. Type q or Ctrl-D at any prompt to leave."""
from kin import ATLAS, Family, reading, tree

TRAIN = Family(ATLAS["training"])
BAR = "─" * 36


def ask(label):
    try:
        value = input(label + " › ").strip()
    except (EOFError, KeyboardInterrupt):
        value = "q"
    if value.lower() == "q":
        print("\n收好铁盒。下回可从第一章重新拆信。")
        raise SystemExit(0)
    return value


def diagram(label, rows):
    print(f"\n〔{label} · 生年簿〕")
    print("\n".join("  " + row for row in tree(rows)))


def letter(card):
    writer, reader, word, prose = card
    print(f"  {writer} → {reader}　「{word}」\n    {prose}")


def desk(chapter, asked):
    diagram("苇汊", ATLAS["training"])
    print("\n〔已经拆开的家书〕")
    for card in chapter["letters"]:
        letter(card)
    for i in asked:
        letter(chapter["queries"][i])
    print(f"\n〔校勘两种解释 · {chapter['focus']}〕\n  {chapter['scope']}")
    for tag, (_, label, meaning) in zip(("A", "B"), chapter["options"]):
        print(f"  {tag}　{label}　{meaning}")
    print("\n〔选一位写回信〕")
    for i, (writer, reader, _, _) in enumerate(chapter["queries"]):
        print(f"  {i+1}　问{writer}如何称呼{reader}" + ("　〔已问〕" if i in asked else ""))


def learn(chapter):
    asked = []
    desk(chapter, asked)
    while True:
        cmd = ask(f"余票 {2-len(asked)}　1–3 探问／A B 盖印／? 重读／R 重置／Q 离开").lower()
        if cmd == "?":
            desk(chapter, asked)
        elif cmd == "r":
            asked.clear()
            print("重新装入本章。两枚邮票已备好。")
            desk(chapter, asked)
        elif cmd in ("1", "2", "3"):
            i = int(cmd)-1
            if i not in asked and len(asked)==2:
                print("邮票已用尽。可提交有证据的解释，或输入 R 重开本章。")
                continue
            if i not in asked:
                asked.append(i)
            print("回信到埠")
            letter(chapter["queries"][i])
        elif cmd in ("a","b"):
            option = chapter["options"][int(cmd=="b")]
            evidence = chapter["letters"] + [chapter["queries"][i] for i in asked]
            counter = TRAIN.first_conflict(option[0], evidence)
            if counter:
                predicted = TRAIN.word(counter[0],counter[1],option[0])
                print(f"退印。按此解释，{counter[0]}应写「{predicted}」。反例原信是")
                letter(counter)
                continue
            if all(TRAIN.first_conflict(o[0],evidence) is None for o in chapter["options"]):
                print("证据仍有歧义。两种解释都读得通，先问一对会让 A、B 预测不同的人。")
                continue
            print(f"\n已入词簿　{option[1]}。")
            return option[0]
        else:
            print("请输入一个菜单字符，? 可重读本页。")


def deliver(chapter, rules):
    family = Family(chapter["family"])
    roster = list(family.parent)
    print(f"\n{BAR}\n待投　{chapter['object']} ／ {chapter['destination']}")
    diagram(chapter["destination"],chapter["family"])
    print("\n〔信封残字 · 所有落款指向同一人〕")
    for writer,axis,word,prose in chapter["fragments"]:
        focus = ATLAS["chapters"][axis]["focus"]
        print(f"  {writer} 留下{focus}「{word}」\n    {prose}")
    print("\n〔词簿〕")
    for chapter_data, rule in zip(ATLAS["chapters"],rules):
        print("  " + next(o[2] for o in chapter_data["options"] if o[0]==rule))
    print("\n本户所有人均列于此。写信人不称呼自己。")
    for i,name in enumerate(roster,1):
        print(f"  {i}　{name}",end="\n" if i%4==0 or i==len(roster) else "  ")
    while True:
        answer = ask("填写收件人姓名或编号，Q 离开")
        if answer in roster:
            name = answer
        elif answer in [str(i) for i in range(1,len(roster)+1)]:
            name = roster[int(answer)-1]
        else:
            print("人名簿里没有这一项，请再核对一次。")
            continue
        wrong = family.mismatch(name,chapter["fragments"],rules)
        if wrong:
            writer,actual,pred = wrong
            explanation = f"应写「{pred}」" if pred else "此类称呼不适用于两人"
            print(f"退回信封。{writer}致{name}时，{explanation}；信上保留「{actual}」。请再投一次。")
        else:
            print(f"妥投 · {name}\n{chapter['receipt']}")
            return name


def main():
    print("苇渡邮务所　／　失名信箱\n\n没有署名的家书\n" + BAR)
    print("把三件旧物寄回家。先读已拆家书与生年簿，再用两枚邮票问亲属。")
    print("每章两种词义只有一种成立。取得能排除另一种的回信后盖印，去另一户投递。")
    print("树枝连起一位亲长和孩子。每人只列一位亲长；同一亲长的孩子同辈。")
    rules, receipts = [], []
    for i,chapter in enumerate(ATLAS["chapters"],1):
        print(f"\n{BAR}\n第 {i} 封　{chapter['title']}\n{chapter['opening']}")
        rules.append(learn(chapter))
        receipts.append(deliver(chapter,rules))
    print("\n三件旧物均已妥投。\n\n封底 ／ 称呼复原簿")
    print("下列全词依次是词头与尾字，列出原信、所有可选回信及信封残字。")
    for line in reading(rules,receipts):
        print(line)
    print("\n合上铁盒。渡口又有了一处可以收信的地方。")


if __name__=="__main__":
    main()
