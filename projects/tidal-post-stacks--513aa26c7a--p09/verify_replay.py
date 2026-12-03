"""Play both paper logs against printed cards, check the branch and reopen it."""
from functools import lru_cache
from pathlib import Path
import tempfile
from post import Voyage
from verify import ROOT, cli, manual, printed


def paper_result(pack, route):
    cards=printed(pack/"cards.svg","card")
    tickets=printed(pack/"journal.svg","ticket")
    piles=tuple((i,) for i in range(len(cards)))

    @lru_cache(None)
    def deliverable(piles,tickets):
        if not piles:
            return not tickets
        return any(deliverable(*dest) for _,dest in manual(cards,piles,tickets))

    outcomes=[]
    for cmd in route:
        piles,tickets=dict(manual(cards,piles,tickets))[cmd]
        outcomes.append(deliverable(piles,tickets))
    return outcomes


def test(root):
    src=ROOT/"examples/branch.json"
    original=src.read_bytes()
    retry=root/"retry.json"
    pack=root/"paper"
    cli("print",src,pack)
    for name,won in (("branch-loss",False),("branch-delivered",True)):
        log=ROOT/"examples"/(name+".txt")
        moves=log.read_text().split()[2:]
        results=paper_result(pack,moves)
        out=cli("replay",src,"--log",log,"--retry",retry)
        assert out.count("仍有胜线")==sum(results)-int(won)
        assert out.count("已无胜线")==results.count(False)
        if won:
            assert all(results) and "全数送达" in out and "首次失去胜线" not in out
        else:
            assert results==[True]*8+[False] and "首次失去胜线：第 9 步 L1" in out
            assert "记录末尾停航" in out and "试走" not in out
            assert Voyage.load(retry).log==moves[:8]
            reopened=cli("play",retry,stdin="S1\nS1\nquit\n")
            assert "步 8" in reopened and "全数送达。" in reopened
            print("重开分叉存档，第 8 步改走 S1 S1 后全数送达。")
        print(out.replace(str(retry),"<retry.json>").rstrip())
    assert src.read_bytes()==original
    saved=retry.read_bytes()
    for args,expected in [
        (["L2","L1","S99"],"第 3 步 'S99' 有误；前 2 步合法"),
        (["L2","?","S1"],"第 2 步 '?' 有误；前 1 步合法"),
        (["L2","--voyage","78F7CCB784"],"航次不符"),
        (["--log",ROOT/"examples/branch-loss.txt","--voyage","DEADBEEF"],"由记录文件提供"),
    ]:
        msg=cli("replay",src,*args,"--retry",retry,code=2)
        assert expected in msg and retry.read_bytes()==saved
        print(msg.strip())
    msg=cli("replay",ROOT/"examples/ferry.json","L2","L1","--retry",retry)
    assert "首次失去胜线：第 1 步 L2" in msg and "记录末尾停航" not in msg
    assert Voyage.load(retry).log==[]
    print("示例九牌局两步合法，第 1 步已失胜线，第 2 步仍可操作，保存第 0 步。")
    # Even a midgame save identifies the initial deal printed on the sheet.
    cli("play",src,stdin=f"L2\nsave {retry}\nquit\n")
    out=cli("replay",retry,"l2","l1","--voyage","aeb2981075")
    assert "仍有胜线" in out and out.count("仍有胜线")==2
    print("带历史存档按纸样起点复核，两步与纸上位置一致。")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temporary:
        test(Path(temporary))
