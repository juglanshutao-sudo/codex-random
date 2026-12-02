"""Exercise public commands and compare the solver with physical-card enumeration."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from game import Solver, generate, branches
from post import Voyage, encode_move

ROOT = Path(__file__).resolve().parent


def manual(cards, piles, tickets):
    """Paper model: each pile is an ordered sequence of original card indices."""
    for i,pile in enumerate(piles):
        top = cards[pile[0]][0]
        total = sum(cards[k][1] for k in pile)
        if tickets and (top,total)==tickets[0]:
            yield "S"+str(i+1), (piles[:i]+piles[i+1:],tickets[1:])
        if i+1<len(piles):
            right = piles[i+1]
            if top==cards[right[0]][0] or total==sum(cards[k][1] for k in right):
                for side,joined in [("L",pile+right),("R",right+pile)]:
                    yield side+str(i+1), (piles[:i]+(joined,)+piles[i+2:],tickets)


def oracle(cards,orders):
    solver = Solver(10000)
    seen = set()
    leaves = 0
    def walk(piles,tickets):
        nonlocal leaves
        summarized = tuple((cards[p[0]][0],sum(cards[k][1] for k in p)) for p in piles)
        state = summarized,tickets
        possibilities = list(manual(cards,piles,tickets))
        outcomes = [walk(*next_state) for _,next_state in possibilities]
        expected = any(outcomes) if possibilities else not piles and not tickets
        if not possibilities:
            leaves += 1
        assert solver.wins(state)==expected,(cards,piles,tickets)
        seen.add(state)
        return expected
    won = walk(tuple((i,) for i in range(len(cards))),orders)
    return len(seen),leaves,won


def cli(*args, stdin="", code=0):
    p = subprocess.run([sys.executable,"-B",str(ROOT/"post.py"),*map(str,args)],
                       input=stdin,text=True,capture_output=True)
    assert p.returncode==code,(args,p.returncode,p.stderr)
    return p.stdout if not code else p.stderr


def printed(path,kind):
    root=ET.parse(path).getroot()
    assert root.get("width")=="210mm" and root.get("height")=="297mm"
    ns = {"v":"http://www.w3.org/2000/svg"}
    result=[]
    for i,g in enumerate(root.findall(f".//v:g[@data-{kind}]",ns),1):
        assert int(g.get("data-"+kind))==i
        mark,weight=g.get("data-mark"),int(g.get("data-weight"))
        labels=[v.text for v in g.findall("v:text",ns)]
        if kind=="card":
            assert f"邮牌   {i:02d}" in labels and str(weight) in labels
            assert any(v.startswith(mark+"  /") for v in labels)
        else:
            assert f"第 {i} 站" in labels and f"总重  {weight}" in labels
            assert any(v.startswith(mark+" ·") for v in labels)
        result.append((mark,weight))
    return tuple(result)


def test(tmp):
    total_states = total_leaves = winning_roots = 0
    for marks in itertools.product("AB",repeat=6):
        cards=tuple(zip(marks,[1,2,1,2,1,2]))
        for tickets in [(("A",3),("B",3),("A",3)),(("B",4),("A",2),("B",3))]:
            s,l,w=oracle(cards,tickets)
            total_states+=s
            total_leaves+=l
            winning_roots+=w
    print("六张牌 64 种章序 × 2 份清单；逐状态对照",total_states,
          "个（按局累计）；物理路径终点",total_leaves,"；可赢开局",winning_roots)
    start,save=tmp/"start.json",tmp/"mid.json"
    print("生成",cli("new",start).strip())
    voyage=Voyage.load(start)
    deal=voyage.deal
    assert json.loads(start.read_text())==json.loads((ROOT/"examples/ferry.json").read_text())
    out=tmp/"ink"
    cli("print",start,out)
    cards=printed(out/"cards.svg","card")
    orders=printed(out/"journal.svg","ticket")
    assert cards==deal.cards and orders==deal.orders
    for name in ("cards","journal"):
        assert (out/(name+".svg")).read_bytes()==(ROOT/"examples"/(name+".svg")).read_bytes()
    solver=Solver(10000)
    first=solver.opening(deal)
    assert {win for _,win in first}=={False,True}
    for win in (True,False):
        voyage=Voyage(deal)
        cmd=next(encode_move(m) for m,w in first if w==win)
        piles=tuple((i,) for i in range(len(cards)))
        tickets=orders
        trace=[]
        while cmd:
            ids=[i+1 for i in piles[int(cmd[1:])-1]]
            piles,tickets=dict(manual(cards,piles,tickets))[cmd]
            voyage.move(cmd)
            assert voyage.piles==[tuple(i+1 for i in p) for p in piles]
            assert tickets==voyage.orders
            trace.append(f"{cmd}({','.join(map(str,ids))})")
            cmd=next((encode_move(m) for m,s in branches(voyage.row,voyage.orders)
                      if solver.wins(s)==win),None)
        terminal=cli("play",start,stdin="\n".join(voyage.log+["quit",""]))
        assert ("全数送达。" if win else "停航：无合法步。") in terminal
        assert not list(manual(cards,piles,tickets))
        print("纸面与终端", "胜线" if win else "败线", " → ".join(trace),
              "余堆（牌号）",[[i+1 for i in stack] for stack in piles],"余单",tickets)
        if win:
            cli("play",start,stdin=f"{voyage.log[0]}\nsave {save}\nquit\n")
            saved=Voyage.load(save)
            assert saved.log==voyage.log[:1]
            again=tmp/"undo.json"
            restored=cli("play",save,stdin=f"undo\nsave {again}\nquit\n")
            assert "步 0" in restored
            assert json.loads(again.read_text())==json.loads(start.read_text())
    error=cli("new",start,"--budget",1,code=2)
    assert "预算" in error
    assert "不合法" in cli("play",start,stdin="S9\nquit\n")
    bad=tmp/"bad.json"
    obj=json.loads(start.read_text())
    obj["history"]=["S9"]
    bad.write_text(json.dumps(obj))
    assert "不合法" in cli("show",bad,code=2)
    assert "不相等" in cli("show",make_invalid(tmp,start),code=2)
    print("重开、撤销、非法手、坏历史、重量异常及预算耗尽通过")
    for n in range(9,13):
        d,x=generate(7,n=n)
        assert len(d.cards)==n and 0<x["winning_openings"]<x["openings"]
        print("牌数",n,d.code,x)
    for orders_arg in ("A4,C4,B8","X8,A4,B4"):
        code=2 if orders_arg.startswith("X") else 0
        msg=cli("new",tmp/"custom.json","--tickets",orders_arg,"--attempts",5000,
                "--budget",200000,code=code)
        if code==0:
            assert Voyage.load(tmp/"custom.json").deal.orders == (("A",4),("C",4),("B",8))
        print("指定三单",orders_arg,msg.strip())


def make_invalid(tmp,start):
    obj=json.loads(start.read_text())
    obj["deal"]["orders"][0][1]+=1
    dest=tmp/"weights.json"
    dest.write_text(json.dumps(obj))
    return dest


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temporary:
        test(Path(temporary))
