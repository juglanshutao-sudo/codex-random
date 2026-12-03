"""Check the CLI and Icarus against absolute handshake counts with delayed copies."""
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def word_gray(count, depth):
    word = count % (2 * depth)
    return word ^ (word >> 1)


def expected_rows(depth, events):
    writes = reads = 0
    w_seen = r_seen = (0, 0)
    empty, full = True, False
    queue = []
    for event in events:
        w, r = 'W' in event['edges'], 'R' in event['edges']
        add = w and 'put' in event and not full
        pop = r and event.get('take', False) and not empty
        before = len(queue)
        assert not pop or before > 0
        assert not add or before < depth
        value = queue.pop(0) if pop else None
        if add:
            queue.append(event['put'])
        row = dict(wrote=add, read=pop, out=value, before=before, after=len(queue),
                   pre_empty=empty, pre_full=full)
        old_w, old_r = writes, reads
        if w:
            writes += add
            full = writes - r_seen[1] == depth
            r_seen = old_r, r_seen[0]
        if r:
            reads += pop
            empty = reads == w_seen[1]
            w_seen = old_w, w_seen[0]
        row.update(wb=writes%(2*depth),rb=reads%(2*depth),full=full,empty=empty)
        for k, val in [('wg',writes),('rg',reads),('w_to_r1',w_seen[0]),('w_to_r2',w_seen[1]),
                       ('r_to_w1',r_seen[0]),('r_to_w2',r_seen[1])]:
            row[k] = word_gray(val,depth)
        yield row


def invoke(program, *args):
    return subprocess.run([sys.executable,'-B',str(ROOT/program),*map(str,args)],
                          text=True, capture_output=True)


def events_for(depth, count):
    rng = random.Random(1997+depth)
    events = []
    for i in range(count):
        edges = ('W', 'R', 'WR', 'WR')[rng.randrange(4)]
        event = {'t':i*i+7, 'edges':edges}
        if 'W' in edges and i % 7:
            event['put'] = (0, 65535, i % 65536)[i%3]
        if 'R' in edges:
            event['take'] = i%8 != 0
        events.append(event)
    return events


with TemporaryDirectory() as folder:
    path = Path(folder)/'schedule.json'
    for depth, count in [(2, 801), (8, 1201), (32, 1601), (65536, 17)]:
        events = events_for(depth,count)
        path.write_text(json.dumps({'depth':depth,'events':events}))
        proc = invoke('ferry.py','--json',path)
        assert proc.returncode == 0,proc.stderr
        observed = json.loads(proc.stdout)
        for n,(expected,actual) in enumerate(zip(expected_rows(depth,events), observed['trace'], strict=True)):
            assert all(actual[k] == v for k,v in expected.items()), (depth,n,expected,actual)
        rtl = invoke('rtl_check.py',path)
        assert rtl.returncode == 0,rtl.stderr
        assert json.loads(rtl.stdout)['total_events'] == count
        s = observed['summary']
        print('depth', depth, 'edges',count,'reads/writes',s['reads'],s['writes'],
              'full pointer wraps R/W',s['read_wraps'],s['write_wraps'],
              'simultaneous',s['simultaneous_transfers'],'conservative R/W',s['conservative_reads'],s['conservative_writes'])
    for name, obj in [('nonpower',{'depth':3,'events':[]}),
                      ('duplicate-time',{'depth':2,'events':[{'t':9,'edges':'R'},{'t':9,'edges':'W'}]}),
                      ('wrong-domain',{'depth':2,'events':[{'t':1,'edges':'R','put':0}]}),
                      ('word-65536',{'depth':8,'events':[{'t':1,'edges':'WR','put':65536}]})]:
        path.write_text(json.dumps(obj))
        result = invoke('ferry.py','--json',path)
        assert result.returncode == 2 and result.stderr and not result.stdout
        print(name,'exit',result.returncode,result.stderr.strip())
