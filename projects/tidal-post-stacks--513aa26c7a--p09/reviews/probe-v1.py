"""Run from the reviewed project root. Uses post.py only through its CLI."""
import json
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET

def cli(*args, stdin=None):
    result = subprocess.run([sys.executable, "-B", "post.py", *map(str, args)],
                            input=stdin, text=True, capture_output=True)
    return result.returncode, result.stdout, result.stderr

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    save = root / "launch.json"
    rc, out, err = cli("new", save, "--seed", "845", "--cards", "10")
    assert rc == 0, err
    print("new --seed 845 --cards 10", out.strip())
    deal = json.loads(save.read_text())["deal"]
    cards = tuple(tuple(p) for p in deal["cards"])
    targets = tuple(tuple(p) for p in deal["orders"])

    @lru_cache(None)
    def endings(row, ticket):
        if not row:
            return {ticket == 3: ()}
        possible = []
        for i, (symbol, mass) in enumerate(row):
            if ticket < 3 and targets[ticket] == row[i]:
                possible.append(("S", i, row[:i]+row[i+1:], ticket+1))
            if i+1 < len(row):
                other, amount = row[i+1]
                if symbol == other or mass == amount:
                    for side, top in [("L",symbol),("R",other)]:
                        possible.append((side,i,row[:i]+((top,mass+amount),)+row[i+2:],ticket))
        found = {}
        for side, i, after, next_ticket in possible:
            for success, tail in endings(after, next_ticket).items():
                found.setdefault(success, (side+str(i+1),)+tail)
        return found or {False:()}

    for success, route in sorted(endings(cards, 0).items()):
        result = cli("play", save, stdin="\n".join((*route, "quit"))+"\n")
        expected = "全数送达。" if success else "停航：无合法步。"
        assert expected in result[1] and "未执行：" not in result[1]
        print("winning" if success else "losing", *route, expected)
    route = endings(cards,0)[True]
    mid = root/"mid.json"
    result = cli("play", save, stdin=f"S99\n{route[0]}\nsave {mid}\nquit\n")
    result2 = cli("play", mid, stdin="undo\nhint\nquit\n")
    assert "未执行：" in result[1] and "步 0" in result2[1] and "试走 " in result2[1]
    print("illegal move / save / reopen / undo / hint", "OK")
    pair = root/"pair"
    assert cli("print", save, pair)[0] == 0
    art = ET.parse(pair/"cards.svg").getroot()
    assert [(g.get("data-mark"),int(g.get("data-weight"))) for g in art.iter() if g.get("data-card")] == list(cards)
    print("paper matches all",len(cards),"cards")
    before = (pair/"cards.svg").read_bytes()
    (pair/"journal.svg").chmod(0o444)
    rc, out, err = cli("print", "examples/ferry.json", pair)
    print("blocked second sheet",rc,err.replace(str(pair),"<pack>").strip(),
          "first sheet changed:",(pair/"cards.svg").read_bytes()!=before)
