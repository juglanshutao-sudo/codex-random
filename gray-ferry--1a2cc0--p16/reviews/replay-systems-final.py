"""Check standard-input VCD events and independently search a one-marker FIFO abstraction."""
from collections import deque
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def wave_snapshots(vcd):
    identifiers, state, snapshots = {}, {}, {}
    time = None
    for line in vcd.splitlines():
        fields = line.split()
        if line.startswith('$var'):
            identifiers[fields[3]] = (fields[4], int(fields[2]))
        elif line.startswith('#'):
            if time is not None:
                assert time not in snapshots
                snapshots[time] = state.copy()
            time = int(line[1:])
        elif line.startswith(('0','1','b')):
            if line.startswith('b'):
                bits, signal = fields
                number = int(bits[1:],2)
            else:
                number, signal = int(line[0]),line[1:]
            name,width = identifiers[signal]
            assert 0 <= number < 1 << width
            state[name] = number
    snapshots[time] = state.copy()
    return snapshots


def check_wave():
    case = json.loads((ROOT/'examples/collision.json').read_text())
    with TemporaryDirectory() as folder:
        output = Path(folder)/'received.vcd'
        proc = subprocess.run([sys.executable,'-B',str(ROOT/'ferry.py'),'-','--vcd',str(output)],
                              text=True,input=json.dumps(case),capture_output=True)
        assert proc.returncode == 0,proc.stderr
        frames = wave_snapshots(output.read_text())
        assert list(frames) == [0] + [3*e['t']+k for e in case['events'] for k in (1,2,3)]
        def expect(i, **items):
            for name,val in items.items():
                assert frames[i][name] == val,(i,name,val,frames[i])
        expect(1,put_valid=1,put=0,pre_empty=1)
        expect(2,wclk=1,rclk=1,wrote=1,read=0,wg=1,w_to_r1=0)
        expect(10,wclk=0,rclk=0,before=2)
        expect(11,w_to_r1=3,w_to_r2=0,conservative_read=1)
        expect(17,w_to_r1=3,w_to_r2=3,empty=1)
        expect(23,pre_empty=1,empty=0,read=0,conservative_read=1)
        expect(28,before=3,put=8,pre_empty=0)
        expect(29,wclk=1,rclk=1,wrote=1,read=1,data_out=0,after=3)
        expect(30,wclk=0,rclk=0,read=0,wrote=0)
        expect(32,read=1,data_out=65535)
        print('VCD stdin, 25 snapshots: Gray 3 reaches sync1 @11 and sync2 @17; empty clears @23; simultaneous put 8 / pop 0 @29; pop 65535 @32')


def closure(depth, wrong=False):
    # Binary pointer samples plus the physical address that still contains the
    # unique marker. The independent queue only needs occupancy and its ordinal
    # distance to the chosen marker. -1 means absent.
    period = 2*depth
    start = (0,0,0,0,0,0,False,True,-1,False,0,-1)
    jobs = deque([(start,0)])
    visited = {start}
    while jobs:
        state,dist = jobs.popleft()
        w,r,r1,r2,w1,w2,full,empty,address,chosen,occupancy,rank = state
        for wr,rd in ((1,0),(0,1),(1,1)):
            for word in (('none','ordinary','mark') if wr and not chosen else
                         ('none','ordinary') if wr else ('none',)):
                for request_read in (range(2) if rd else (0,)):
                    push, pop = word != 'none' and not full, bool(request_read and not empty)
                    if pop:
                        assert occupancy
                        index = (r + (wrong and r >= depth)) % depth
                        if (address == index) != (rank == 0):
                            return len(visited),dist+1
                    if push:
                        assert occupancy < depth
                    nxt_w,nxt_r = (w+push)%period,(r+pop)%period
                    next_address, next_rank = address,rank-int(pop and rank>=0)
                    mark = push and word == 'mark'
                    if push and w%depth == address:
                        next_address = -1
                    if mark:
                        next_address, next_rank = w%depth,occupancy-int(pop)
                    next_state = (nxt_w,nxt_r,r if wr else r1,r1 if wr else r2,
                                  w if rd else w1,w1 if rd else w2,
                                  (nxt_w-r2)%period == depth if wr else full,
                                  nxt_r == w2 if rd else empty, next_address, chosen or mark,
                                  occupancy+int(push)-int(pop),next_rank)
                    if next_state not in visited:
                        visited.add(next_state)
                        jobs.append((next_state,dist+1))
    return len(visited),None


check_wave()
for depth in [2,4]:
    states, failure = closure(depth)
    assert failure is None
    print('independent binary pointer / physical marker-slot / queue-rank closure:',depth,states,'states')
states, first = closure(2,wrong=True)
assert first == 13
print('independent breadth-first wrong-address switch:',first,'events to first mismatch')
