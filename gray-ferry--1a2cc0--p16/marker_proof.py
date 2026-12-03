"""Reachability and shortest counterexample for one distinguished accepted write."""
import json
from collections import deque
from dataclasses import replace
from ferry import Event, State, Violation, audit, step


def alphabet(state, introduced):
    # A single distinguished word may be chosen on any successful write.
    for edges in ("W","R","WR"):
        words = (None,)
        if "W" in edges:
            words = (None,0) if introduced or state.full else (None,0,1)
        reads = (False,True) if "R" in edges else (False,)
        for word in words:
            for read in reads:
                yield Event(0, edges, word, read)


def certify(depth, advance=step):
    root=(State((None,)*depth),(),False)
    parents={root:None}
    pending=deque([root])
    edges=0
    marked_writes=marked_reads=0
    while pending:
        node=pending.popleft()
        state, reference, introduced=node
        for event in alphabet(state, introduced):
            new,transfer=advance(state,event)
            expect=deque(reference)
            edges+=1
            marked_writes+=int(transfer.wrote and event.put==1)
            marked_reads+=int(transfer.read and transfer.out==1)
            try:
                audit(expect,depth,event,transfer)
                if len(expect)!=(new.wb-new.rb)%(2*depth):
                    raise Violation("pointer distance disagrees with queue")
                if not new.full and len(expect)==depth or not new.empty and not expect:
                    raise Violation("unsafe local permission")
            except Violation as err:
                path=[event]
                cursor=node
                while parents[cursor]:
                    cursor,action=parents[cursor]
                    path.append(action)
                events=[]
                for t,action in enumerate(reversed(path)):
                    record=dict(t=t,edges=action.edges)
                    if action.put is not None:
                        record["put"]=action.put
                    if action.take:
                        record["take"]=True
                    events.append(record)
                return dict(failing_step=len(events)-1,reason=str(err).split(": ",1)[-1],
                            witness=dict(depth=depth,events=events))
            next_node=(new,tuple(expect),introduced or (transfer.wrote and event.put==1))
            if next_node not in parents:
                parents[next_node]=(node,event)
                pending.append(next_node)
    return dict(depth=depth,states=len(parents),transitions=edges,
                marked_write_transitions=marked_writes,marked_read_transitions=marked_reads)


def wrong_address_after_wrap(state,event):
    # Controlled read-address mutation. Control, queue acceptance and flags stay intact.
    nxt,transfer=step(state,event)
    depth=len(state.mem)
    if transfer.read and state.rb>=depth:
        transfer=replace(transfer,out=state.mem[(state.rb+1)%depth])
    return nxt,transfer


def report():
    closure=[certify(d) for d in (2,4)]
    for entry in closure:
        assert entry["marked_read_transitions"]>0 and entry["marked_write_transitions"]>0
    mutant=certify(2,wrong_address_after_wrap)
    assert "expected " in mutant["reason"] and "read " in mutant["reason"]
    return dict(certificate=closure,wrong_read_address_after_wrap=mutant)


if __name__=="__main__":
    print(json.dumps(report(),indent=2))
