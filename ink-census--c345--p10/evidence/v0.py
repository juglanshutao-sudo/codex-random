"""Single-frame six-watch prototype. Run independently of the full game."""
from collections import Counter

orders = {"A": ("春信", 2, 6), "B": ("春信", 3, 7), "C": ("春灯", 5, 10)}
supply = Counter("春信灯")
routes = {
    "保版加印": ["排 A", "印 A", "印 B", "拆", "排 C", "拆"],
    "立刻拆版": ["排 A", "印 A", "拆", "排 C", "印 C", "拆"],
    "全班歇工": ["歇"] * 6,
}

def run(moves):
    frame, score, printed = "", 0, set()
    for watch, command in enumerate(moves, 1):
        verb, *args = command.split()
        if verb == "排":
            word = orders[args[0]][0]
            assert not frame and not (Counter(word) - supply)
            frame = word
        elif verb == "印":
            key = args[0]
            word, due, wage = orders[key]
            assert key not in printed and frame == word and watch <= due
            printed.add(key)
            score += wage
        elif verb == "拆":
            assert frame
            frame = ""
        else:
            assert verb == "歇"
        print(f"  {watch} {command:4} | 留版 {frame or '空'} | 已收 {score}")
    return score - 2 * bool(frame)

if __name__ == "__main__":
    results = []
    for label, route in routes.items():
        print(label)
        results.append(run(route))
        print("净分", results[-1])
    assert results == [13, 16, 0]
