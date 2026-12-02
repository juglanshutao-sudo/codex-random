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
assert len(before & after)>8000
print(f"append_stress pieces=4096 height={h.roots[-1].height} shared_nodes={len(before & after)} previous_nodes={len(before)}")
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
    assert rows==(base/'evidence/demo.jsonl').read_bytes()
    assert exported.read_bytes()=='犬😀\n'.encode()
    assert json.loads(cli(saved,'--append',base/'reopen.json','--export',exported).splitlines()[-1])['result']=='猫😀!\n'
    assert exported.read_bytes()=='猫😀!\n'.encode()
    old=saved.read_bytes()
    bad=Path(tmp)/'bad'
    bad.write_text('[{"op":"checkout","version":999}]')
    cli(saved,'--append',bad,'--save',saved,ok=False)
    assert saved.read_bytes()==old
print("validation, fork, export, save/reopen, failed save integrity: passed")
