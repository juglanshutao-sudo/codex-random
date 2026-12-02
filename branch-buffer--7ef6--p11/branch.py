"""Run a UTF-8 JSON trace or reopen one and apply additional commands."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from buffer import History, chunks, position, offset

ARGS = dict(edit=['start','end','text'], checkout=['version'], position=['at'],
            offset=['line','column'], text=[], graph=[])


def read(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON field: {key!r}")
            obj[key] = value
        return obj
    return json.loads(path.read_bytes().decode('utf8'), object_pairs_hook=unique)


def aliases(a, b):
    if a is None or b is None:
        return False
    if a.resolve() == b.resolve():
        return True
    try:
        return a.samefile(b)
    except FileNotFoundError:
        return False


def execute(h, cmd):
    if not isinstance(cmd,dict):
        raise ValueError("command must be an object")
    op = cmd.get('op')
    if not isinstance(op,str) or op not in ARGS or set(cmd) != {'op',*ARGS[op]}:
        raise ValueError(f"invalid command or arguments: {cmd!r}")
    args = [cmd[k] for k in ARGS[op]]
    n = h.roots[h.head]
    if op == 'position':
        return position(n,*args)
    if op == 'offset':
        return offset(n,*args)
    if op == 'text':
        return ''.join(chunks(n))
    return getattr(h,op)(*args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace',type=Path,help='JSON object containing initial and commands')
    parser.add_argument('--append',type=Path,help='JSON command array executed after reopening')
    parser.add_argument('--save',type=Path,help='atomically save combined trace after success')
    parser.add_argument('--export',type=Path,help='write final checked-out version as UTF-8')
    args = parser.parse_args()
    for dest in (args.save, args.export):
        for src in (args.trace, args.append):
            if aliases(dest, src):
                raise ValueError("output must differ from each input file")
    if aliases(args.save, args.export):
        raise ValueError("save and export paths must differ")
    data = read(args.trace)
    if not isinstance(data,dict) or set(data) != {'initial','commands'}:
        raise ValueError("expected initial and commands")
    h = History(data['initial'])
    commands = data['commands']
    extra = read(args.append) if args.append else []
    if not isinstance(commands,list) or not isinstance(extra,list):
        raise ValueError("commands must be an array")
    for i,cmd in enumerate(commands+extra):
        try:
            result = execute(h,cmd)
        except ValueError as exc:
            raise ValueError(f"command {i}: {exc}") from exc
        if not args.append or i >= len(commands):
            print(json.dumps(dict(step=i,head=h.head,result=result),ensure_ascii=False))
    if args.export:
        atomic(args.export,''.join(chunks(h.roots[h.head])))
    if args.save:
        atomic(args.save,json.dumps(dict(initial=data['initial'],commands=commands+extra),ensure_ascii=False))


def atomic(path,text):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(text.encode('utf8'))
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError) as exc:
        sys.exit(f"branch: {exc}")
