#!/usr/bin/env python3
"""Run the frozen prototype, finite-flight oracle and real CLI exports, offline."""
import csv
from itertools import product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
from score import Score, ScoreError
from evidence.focus_check import check_focus

HERE = Path(__file__).resolve().parent
E = HERE / "evidence"


def run(*args):
    return subprocess.run([sys.executable, "-B", *map(str, args)], cwd=HERE,
                          text=True, capture_output=True)


def check_window(word):
    # Absolute-time simulation. Count real arrivals, excluding zero reservations.
    heights = [int(c) for c in word]
    n = len(heights)
    low, high = -8, 2*n+6
    arrivals = {t: [] for t in range(low, high)}
    for t in range(low-max(heights), high):
        h = heights[t % n]
        if h and t+h in arrivals:
            arrivals[t+h].append(t)
    valid = all(len(events) == int(heights[t % n] > 0) for t, events in arrivals.items())
    try:
        score = Score(word)
    except ScoreError:
        assert not valid, word
        return False
    assert valid and n*score.balls == sum(heights), word
    # Half-open occupancy includes holds. Every ball must span every cut exactly once.
    for t, events in arrivals.items():
        active = [score.prop(s) for s in range(t-max(heights)+1, t+1)
                  if s+heights[s % n] > t]
        assert len(set(active)) == len(active) == score.balls, (word, t)
        for first in ("左", "右"):
            beat = score.beat(t, first)
            if events:
                assert beat.previous == events[0], (word, t)
                assert score.prop(events[0]) == beat.prop == score.prop(beat.due)
                assert (beat.hand == beat.to_hand) == (beat.height % 2 == 0)
            else:
                assert (beat.prop, beat.previous, beat.due, beat.to_hand) == ("", None, None, "")
    # Find the first exact recurrence of a complete per-beat signature by direct comparison.
    def signature(t):
        return (heights[t % n], t % 2, score.prop(t))
    period = score.full_period
    seq = [signature(t) for t in range(2*period)]
    assert next(k for k in range(1, period+1) if seq[:period] == seq[k:k+period]) == period
    return True


def inspect_svg(path, score, start, count):
    root = ET.parse(path).getroot()
    ns = {"s": "http://www.w3.org/2000/svg"}
    for page, panel in enumerate(root.findall(".//s:clipPath", ns)):
        a = start+12*page
        b = min(start+count, a+12)
        found = []
        clip_ref = f"url(#{panel.attrib['id']})"
        for group in root.findall(".//s:g", ns):
            if group.get("clip-path") != clip_ref:
                continue
            for arc in group.findall("s:path", ns):
                t, end = int(arc.get("data-from")), int(arc.get("data-to"))
                assert ("stroke-dasharray" in arc.attrib) == (end-t == 2)
                found.append((t, end, arc.get("data-ball")))
        expect = [(t, t+score.hs[t % score.n], score.prop(t))
                  for t in range(a-max(score.hs), b)
                  if score.prop(t) and t+score.hs[t % score.n] > a]
        assert sorted(found) == expect, (a, b, found, expect)
    assert len(root.findall(".//s:clipPath", ns)) == (count+11)//12


def check_focus_export(cli, root, word, ball, start, length, first, golden=None):
    target=root/(golden or ('focus-'+word))
    cmd=[cli,word,'--ball',ball,'--first',first,'--start',start,*length]
    proc=run(*cmd,'--out',target)
    assert proc.returncode==0,proc.stderr
    text=(target/'score.md').read_text()
    stdout=run(*cmd)
    assert stdout.returncode==0 and stdout.stdout and text.startswith(stdout.stdout.rstrip())
    assert '负拍指第 0 拍之前' in text
    if golden:
        for name in ('score.md','paths.svg','beats.csv'):
            assert (target/name).read_bytes()==(E/'v3'/golden/name).read_bytes()
    with (target/'beats.csv').open() as stream:
        rows=list(csv.DictReader(stream))
    score=Score(word)
    count=score.ball_period(ball.upper()) if length==['--cycle'] else int(length[-1])
    end=start+count-1
    assert f'第 {start} 至 {end} 拍' in text
    assert int(rows[0]['beat'])<start<=int(rows[0]['next_beat'])
    assert int(rows[-1]['beat'])<=end<int(rows[-1]['next_beat'])
    assert all(r['ball']==ball.upper() for r in rows)
    svg=ET.parse(target/'paths.svg').getroot()
    ns={'s':'http://www.w3.org/2000/svg'}
    arcs=svg.findall('.//s:path',ns)
    assert [(a.get('data-from'),a.get('data-to'),a.get('data-ball')) for a in arcs]==[
        (r['beat'],r['next_beat'],r['ball']) for r in rows]
    assert all(('stroke-dasharray' in a.attrib)==(r['value']=='2') for a,r in zip(arcs,rows))
    nodes=svg.findall('.//s:circle',ns)
    assert [(c.get('data-beat'),c.get('data-hand')) for c in nodes]==[
        (r['beat'],r['hand']) for r in rows]+[(rows[-1]['next_beat'],rows[-1]['next_hand'])]


def main():
    probe = run(E / "v0/probe.py")
    assert probe.returncode == 0 and probe.stdout == (E / "v0/actual.txt").read_text()
    print("V0 绝对拍到达表逐字复现：3、423、501、432")
    cascade = Score("3")
    assert [cascade.prop(t) for t in range(7)] == list("ABCABCA")
    assert (cascade.balls, cascade.hand_period, cascade.full_period) == (3, 2, 6)
    four = Score("423423")
    assert four.word == "423" and [four.prop(t) for t in range(6)] == list("ABCBAC")
    assert Score("501").prop(1) == "" and Score("0").balls == 0
    print("手算级联 ABCABC；423 前六拍 ABCBAC；501 空拍及全空谱正确")
    for n in range(1, 5):
        accepted = sum(check_window("".join(digits)) for digits in product("012345", repeat=n))
        print(f"原串长 {n}，绝对拍穷举 {6**n} 首，合法 {accepted} 首；验证占用守恒/上拍/球号/手别/最短复位")
    cli = HERE / "flightword.py"
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for word, start, count, first, golden in (
            ("423", 0, 12, "right", "drill-423"), ("501", -2, 8, "left", "zero-501"),
            ("0", -13, 35, "left", None), ("f", 30, 96, "right", None),
            ("a", 0, 1, "left", None), ("531", 999999, 14, "left", None),
        ):
            dest = root / word
            proc = run(cli, word, "--start", start, "--beats", count, "--first", first, "--out", dest)
            assert proc.returncode == 0, proc.stderr
            assert {p.name for p in dest.iterdir()} == {"score.md", "paths.svg", "beats.csv"}
            if golden:
                for p in dest.iterdir():
                    assert p.read_bytes() == (E/"v1"/golden/p.name).read_bytes(), p.name
                assert '负拍指第 0 拍之前' in (dest/'score.md').read_text()
                assert '上次动作、下次动作都可能在窗口之外' in (dest/'score.md').read_text()
            with (dest/"beats.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            assert len(rows) == count and int(rows[0]["beat"]) == start
            inspect_svg(dest/"paths.svg", Score(word), start, count)
        # Public CLI must reject malformed syntax and bounds, leave prior exports intact.
        for args in [("40x",), ("",), ("[33]",), ("3", "--beats", "0"), ("3", "--beats", "97"),
                     ("3", "--start", "1000000"), ("4"*65,), ("3", "--out", root/"423")]:
            proc = run(cli, *args)
            assert proc.returncode == 2 and "Traceback" not in proc.stderr, args
        err = run(cli, "432", "--out", root/"invalid")
        assert err.returncode == 2 and err.stderr == (E/"v1/conflict-432.txt").read_text()
        assert not (root/"invalid").exists()
        assert "规定空手" in run(cli, "10").stderr
        assert (root/"423/score.md").read_bytes() == (E/"v1/drill-423/score.md").read_bytes()
        check_focus_export(cli,root,'501','a',-2,['--cycle'],'left','501-a')
        check_focus_export(cli,root,'423','A',3,['--beats','6'],'right','423-a')
        check_focus_export(cli,root,'501','A',1,['--beats','1'],'left')
        check_focus_export(cli,root,'42'+'3'*61,'B',-10**18-17,['--cycle'],'right')
        for args in [('3','--ball','Z'),('501','--ball','AA'),('0','--ball','A'),
                     ('3','--cycle'),('3','--ball','A','--cycle','--beats','1')]:
            assert run(cli,*args,'--out',root/'refuse').returncode==2
            assert not (root/'refuse').exists()
    print("真实 CLI：6 套导出 / 2 套全文件字节比对 / 起手和负拍 / 跨页、截断与 2 的持球线 / 10 类拒绝")
    print("单球 CLI：4 套导出 / 2 套全文件字节比对 / 无窗内动作、跨界持球、126 拍全轮与 5 类拒绝")
    check_focus()
    print("PASS")


if __name__ == "__main__":
    main()
