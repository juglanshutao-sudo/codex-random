"""Decode the exported VCD, then check it with absolute (never wrapping) token counts."""
import json
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory

from ferry import parse, run
from verify import schedules
from waveform import export_vcd

HERE=Path(__file__).resolve().parent


def snapshots(path):
    names,values={},{}
    current=None
    for line in path.read_text().splitlines():
        parts=line.split()
        if line.startswith("$var "):
            names[parts[3]]=parts[4]
        elif line.startswith("#"):
            if current is not None:
                yield current,values.copy()
            current=int(line[1:])
        elif line.startswith("b"):
            values[names[parts[1]]]=int(parts[0][1:],2)
        elif line and line[0] in "01":
            values[names[line[1:]]]=int(line[0])
    if current is not None:
        yield current,values.copy()


def check(path,depth,events):
    rows=iter(snapshots(path))
    t,base=next(rows)
    assert t==0 and base["empty"]==base["pre_empty"]==1
    assert all(v==0 for k,v in base.items() if k not in ("empty","pre_empty"))
    w=r=last=0
    seen_w=deque((0,0),maxlen=2)
    seen_r=deque((0,0),maxlen=2)
    contents=deque()
    full,empty=False,True
    simultaneous=c_reads=c_writes=0
    def code(n):
        mod=n%(2*depth)
        return mod^(mod>>1)
    for event in events:
        setup,pre=next(rows)
        edge,post=next(rows)
        release,off=next(rows)
        assert (setup,edge,release)==(3*event.t+1,3*event.t+2,3*event.t+3)
        we,re="W" in event.edges,"R" in event.edges
        add=we and event.put is not None and not full
        pop=re and event.take and not empty
        q=len(contents)
        expected_pre=dict(pre_full=full,pre_empty=empty,put_valid=event.put is not None,
                          put=event.put or 0,take=event.take,before=q,wclk=0,rclk=0)
        assert all(pre[k]==v for k,v in expected_pre.items())
        old_w,old_r=w,r
        if pop:
            last=contents.popleft()
        if add:
            assert q<depth
            contents.append(event.put)
        if we:
            w+=add
            full=w-seen_r[-1]==depth
            seen_r.appendleft(old_r)
        if re:
            r+=pop
            empty=r==seen_w[-1]
            seen_w.appendleft(old_w)
        cw=bool(event.put is not None and not add and q<depth)
        cr=bool(event.take and not pop and q)
        expected=dict(wclk=we,rclk=re,wrote=add,read=pop,wb=w%(2*depth),rb=r%(2*depth),
                      wg=code(w),rg=code(r),w_to_r1=code(seen_w[0]),w_to_r2=code(seen_w[1]),
                      r_to_w1=code(seen_r[0]),r_to_w2=code(seen_r[1]),full=full,empty=empty,
                      after=len(contents),data_out=last,conservative_read=cr,conservative_write=cw)
        assert all(post[k]==v for k,v in expected.items()),(event,expected,post)
        assert not any(off[k] for k in ("rclk","wclk","read","wrote","conservative_read","conservative_write"))
        simultaneous+=add and pop
        c_reads+=cr
        c_writes+=cw
    assert next(rows,None) is None
    return dict(events=len(events),snapshots=3*len(events)+1,simultaneous=simultaneous,
                conservative_reads=c_reads,conservative_writes=c_writes)


if __name__=="__main__":
    results={}
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"fifo.vcd"
        collision=parse(json.loads((HERE/"examples/collision.json").read_text()))
        for name,d,events in [("collision",*collision),*schedules()]:
            export_vcd(path,run(d,events))
            results[name]=check(path,d,events)
    print(json.dumps(results,indent=2))
