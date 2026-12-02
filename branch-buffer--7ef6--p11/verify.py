"""Repeat the structural, independent string-oracle, and command-line checks."""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import subprocess
import sys
import json
from buffer import History, chunks, offset, position

base = Path(__file__).resolve().parent


def audit(n, ids):
    if not n:
        return ''
    ids.add(id(n))
    if n.src:
        assert 0 <= n.start < n.start+n.size <= len(n.src.text)
        text = n.src.text[n.start:n.start+n.size]
        assert (n.height,n.pieces)==(1,1)
    else:
        text = audit(n.left,ids)+audit(n.right,ids)
        assert abs(n.left.height-n.right.height)<=1
        assert n.height==max(n.left.height,n.right.height)+1
        assert n.pieces==n.left.pieces+n.right.pieces
    assert (len(text),text.count('\n'))==(n.size,n.breaks)
    return text


rng = Random(20261201)
initial = 'a\r\n猫😀e\u0301\n'
history = History(initial)
oracle = [initial]
for _ in range(1800):
    parent = rng.randrange(len(oracle)) if rng.random()<.28 else history.head
    history.checkout(parent)
    text = oracle[parent]
    start = rng.randrange(len(text)+1)
    end = rng.randint(start,len(text))
    added = rng.choice(['', '\n\n','猫😀','e\u0301','abcdefgh','\r\n'])
    history.edit(start,end,added)
    assert history.parents[-1]==parent
    oracle.append(text[:start]+added+text[end:])
checks = 0
for root,text in zip(history.roots,oracle,strict=True):
    assert audit(root,set())==text==''.join(chunks(root))
    for i in range(len(text)+1):
        line = text[:i].count('\n')
        column = i-text.rfind('\n',0,i)-1
        assert position(root,i)==[line,column]
        assert offset(root,line,column)==i
        checks += 1
print(f"seed=20261201 versions={len(oracle)} bidirectional_offsets={checks}")

h = History('')
for i in range(4096):
    h.edit(i,i,'x')
before,after = set(),set()
assert audit(h.roots[-2],before)=='x'*4095
assert audit(h.roots[-1],after)=='x'*4096
assert h.roots[-1].pieces == 64 and h.roots[-1].height == 7
assert len(before & after) > 0.9 * len(before)
print(f"append_stress pieces={h.roots[-1].pieces} height={h.roots[-1].height} shared_nodes={len(before & after)} previous_nodes={len(before)}")
for bad in [lambda: h.checkout(False),lambda: h.edit(4,2,''),lambda: position(None,1),
            lambda: offset(h.roots[-1],1,0),lambda: offset(None,0,-1),lambda: h.edit(0,0,'\ud800')]:
    try:
        bad()
    except ValueError:
        continue
    raise AssertionError("bad input accepted")

def cli(*args,ok=True):
    proc = subprocess.run([sys.executable,base/'branch.py',*args],capture_output=True)
    assert (proc.returncode==0)==ok,(proc.stdout,proc.stderr)
    return proc.stdout

with TemporaryDirectory() as tmp:
    saved = Path(tmp)/'trace'
    exported = Path(tmp)/'out'
    rows=cli(base/'demo.json','--save',saved,'--export',exported)
    assert rows==(base/'evidence/demo-v3.jsonl').read_bytes()
    assert exported.read_bytes()=='犬😀\n'.encode()
    assert json.loads(cli(saved,'--append',base/'reopen.json','--export',exported).splitlines()[-1])['result']=='猫😀!\n'
    assert exported.read_bytes()=='猫😀!\n'.encode()
    old=saved.read_bytes()
    bad=Path(tmp)/'bad'
    bad.write_text('[{"op":"checkout","version":999}]')
    cli(saved,'--append',bad,'--save',saved,ok=False)
    assert saved.read_bytes()==old
print("validation, fork, export, save/reopen, failed save integrity: passed")

with TemporaryDirectory() as tmp:
    directory = Path(tmp)
    trace = directory/'trace'
    trace.write_bytes((base/'demo.json').read_bytes())
    append = directory/'append'
    append.write_bytes((base/'reopen.json').read_bytes())
    for origin in (trace,append):
        contents = origin.read_bytes()
        sym = directory/(origin.name+'.sym')
        sym.symlink_to(origin)
        import os
        hard = directory/(origin.name+'.hard')
        os.link(origin,hard)
        for alias in (origin,directory/'..'/directory.name/origin.name,sym,hard):
            for option in ('--save','--export'):
                cli(trace,'--append',append,option,alias,ok=False)
                assert origin.read_bytes()==alias.read_bytes()==contents
    cli(trace,'--export',directory/'out','--save',directory/'out',ok=False)
    for bad_json in ('{"initial":"","initial":"lost","commands":[]}',
                     '{"initial":"","commands":[{"op":"text","op":"graph"}]}'):
        trace.write_text(bad_json)
        cli(trace,ok=False)
print("16 input/output alias cases and duplicate JSON fields rejected")

# Fork on both sides of a block boundary. Retain a Unicode string oracle.
pattern = '猫\n😀e\u0301\r'
s = History('')
snapshots = ['']
for i in range(1024):
    c = pattern[i % len(pattern)]
    s.edit(i,i,c)
    snapshots.append(snapshots[-1]+c)
for parent in (0,1,63,64,65,127,128,511,1024):
    s.checkout(parent)
    text = snapshots[parent]
    i = len(text)//2
    s.edit(i,i,'\nΩ')
    snapshots.append(text[:i]+'\nΩ'+text[i:])
for n, text in zip(s.roots,snapshots,strict=True):
    assert audit(n,set()) == text
    for i in {0,len(text)//2,len(text)}:
        coords = [text.count('\n',0,i), i-text.rfind('\n',0,i)-1]
        assert position(n,i)==coords and offset(n,*coords)==i
print(f"Unicode block-boundary fork oracle: {len(snapshots)} retained versions")


# CLI transcript oracle from the independent V1 review.
def rows(raw):
    return [json.loads(line) for line in raw.splitlines()]

def write(path, data):
    path.write_text(json.dumps(data), encoding="utf8")
    return path

def branch(t):
    archive, dog, cat = [t/x for x in ('archive.json','dog.txt','cat.txt')]
    r = rows(cli(base/'demo.json','--save',archive,'--export',dog))
    assert dog.read_bytes() == '犬😀\n'.encode()
    assert [x['parent'] for x in r[6]['result']] == [None,0,0]
    assert r[4]['result'] == [1,0] and r[5]['result'] == 3
    r = rows(cli(archive,'--append',base/'reopen.json','--export',cat))
    assert r[0]['step'] == 8 and r[0]['head'] == 1 and cat.read_bytes() == '猫😀!\n'.encode()
    print('demo byte exports, two parent links, and fresh-process checkout verified')
    initial = '\u0301a\r\n\r😀\x85\n'
    trace = t/'independent.json'
    versions = [initial]
    commands, expected = [], []
    def query(op, value, **fields):
        commands.append(dict(op=op, **fields))
        expected.append(value)
    def all_coords(s):
        for i in range(len(s)+1):
            pre = s[:i]
            line, column = pre.count('\n'), len(pre.rsplit('\n',1)[-1])
            query('position',[line,column],at=i)
            query('offset',i,line=line,column=column)
    all_coords(initial)
    query('edit',1,start=0,end=len(initial),text='')
    all_coords('')
    query('edit',2,start=0,end=0,text='x\n\n')
    all_coords('x\n\n')
    query('checkout',0,version=0)
    query('edit',3,start=2,end=5,text='𐐷')
    all_coords(initial[:2]+'𐐷'+initial[5:])
    r = rows(cli(write(trace,dict(initial=initial,commands=commands))))
    assert [x['result'] for x in r] == expected
    print(f'{len(expected)} independent CLI operations match a string oracle, including empty root, CRLF, combining and astral scalars')

with TemporaryDirectory() as tmp:
    branch(Path(tmp))
