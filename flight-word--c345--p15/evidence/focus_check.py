"""Independent token queue for focused windows and minimal same-hand returns."""
from itertools import product
from pathlib import Path
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from score import Score, ScoreError


def simulate(score):
    heights=tuple(int(c,16) for c in score.entered)
    n=next(k for k in range(1,len(heights)+1)
           if len(heights)%k==0 and heights[:k]*(len(heights)//k)==heights)
    # Label each physical token on the cut just before beat zero.
    pending={t+heights[t%n]:t for t in range(-max(heights),0) if t+heights[t%n]>=0}
    initial=pending.copy()
    labels={}
    events=[]
    t=0
    while True:
        h=heights[t%n]
        token=pending.pop(t,None)
        if h:
            assert token is not None and t+h not in pending
            # Align the arbitrary token names once per ball, then propagate by landings alone.
            if token not in labels:
                labels[token]=score.prop(t)
            events.append((t,h,labels[token]))
            pending[t+h]=token
        else:
            assert token is None
        t+=1
        if t%n==0 and t%2==0 and {k-t:v for k,v in pending.items()}==initial:
            break
    assert t==score.full_period and len(set(labels.values()))==score.balls
    return n,t,events


def check_focus():
    words={''.join(p) for length in (1,2,3) for p in product('01234',repeat=length)}
    words.update(('423','501','531','441','a','f','42'+'3'*61,'423423'))
    windows=segments=0
    for word in sorted(words):
        try:
            score=Score(word)
        except ScoreError:
            continue
        if not score.balls:
            continue
        n,period,events=simulate(score)
        for ball in sorted({e[2] for e in events}):
            chain=[(t,h) for t,h,p in events if p==ball]
            base=chain[0][0]
            same=[t-base for t,h in chain if t>base and (t-base)%n==0 and (t-base)%2==0]
            cycle=min(same+[period])
            assert score.ball_period(ball)==cycle
            for start,count in [(-10**18-17,1),(-999999,19),(-7,cycle),(0,1),(999999,96)]:
                end=start+count-1
                expected=[(t+k*period,h) for k in range((start-15)//period,end//period+1)
                          for t,h in chain if t+k*period<=end and t+k*period+h>=start]
                for first in ('左','右'):
                    other='右' if first=='左' else '左'
                    hand=lambda t: first if t%2==0 else other
                    rows=list(score.focus(ball,start,count,first))
                    assert [(r.time,r.height,r.due,r.hand,r.to_hand,r.prop) for r in rows]==[
                        (t,h,t+h,hand(t),hand(t+h),ball) for t,h in expected]
                    assert rows[0].time<start<=rows[0].due and rows[-1].due>end
                    assert all(a.due==b.time and a.to_hand==b.hand and b.previous==a.time
                               for a,b in zip(rows,rows[1:]))
                    windows+=1
                    segments+=len(rows)
    # A ball can traverse a window without any action during that window.
    assert [(r.time,r.due) for r in Score('501').focus('A',1,1)]==[(0,5)]
    # Count actual identity probes on the same score/window as an all-beats scan.
    score=Score('f')
    start,count=-999999,96
    with patch.object(score,'prop',wraps=score.prop) as lookup:
        focused=list(score.focus('O',start,count,'左'))
        fast=lookup.call_count
        lookup.reset_mock()
        expected=[t for t in range(start-15,start+count)
                  if score.prop(t)=='O' and t+15>=start]
        scan=lookup.call_count
    assert [r.time for r in focused]==expected and fast<scan
    print(f'独立实体球队列：{windows} 个单球窗口，{segments} 次交接；双起手、负起拍、全轮复位一致')
    print(f'单球 O / f / 96 拍：逐拍筛选 {scan} 次球号查询，沿落点跳转 {fast} 次，均为 {len(focused)} 段')


if __name__=='__main__':
    check_focus()
