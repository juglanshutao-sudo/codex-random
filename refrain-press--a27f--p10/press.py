#!/usr/bin/env python3
"""Refrain Press • draft, revise and print an identity-linked pantoum."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile

import manuscript as m
import workshop


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest='cmd', required=True)

    def command(name, help_text):
        cmd = commands.add_parser(name, help=help_text, description=help_text)
        cmd.add_argument('book', type=Path, help='editable manuscript JSON')
        return cmd

    new = command('new', 'Start a closed pantoum from your lines or an original theme.')
    choice = new.add_mutually_exclusive_group(required=True)
    choice.add_argument('--lines', type=Path, help='UTF-8 source, one mother line per row')
    choice.add_argument('--theme', choices=m.THEMES)
    new.add_argument('--seed', help='text seed for a theme (default 1)')
    new.add_argument('--title')
    new.add_argument('--language', help='BCP 47 language tag, for example zh-Hans')
    command('read','Read the finished poem without markup.')
    trace = command('trace', 'Show occurrences, shared text and deliberate local readings.')
    trace.add_argument('target', nargs='?', help='L2 or 2.1; omit to see all occurrences')
    trace.add_argument('--json', action='store_true')
    edit = command('edit', 'Revise a mother line everywhere it is linked and lock it against reseeding.')
    edit.add_argument('target', help='mother identity L2 or a position such as 2.1')
    edit.add_argument('text')
    vary = command('vary','Set a single reading at stanza.line and record its motivation.')
    vary.add_argument('position')
    vary.add_argument('text')
    vary.add_argument('--why', required=True)
    command('rejoin','Remove a local variant to read the current mother line again.').add_argument('position')
    for name, help_text in [('lock','Preserve a line across reseeding.'),('unlock','Allow a theme line to be reseeded.')]:
        command(name, help_text).add_argument('target')
    command('reseed','Choose new theme lines, preserving locked lines and local variants.').add_argument('seed')
    export = command('export','Write a new reading copy or an echo index for workshop use.')
    export.add_argument('output',type=Path)
    export.add_argument('--format',choices=['text','html','index'],required=True)
    proof = command('proof','Create an editable UTF-8 workshop proof (tab-separated).')
    proof.add_argument('output',type=Path)
    collate = command('collate','Preview all workshop revisions together or apply them atomically.')
    collate.add_argument('sheet',type=Path)
    collate.add_argument('--apply',action='store_true',help='save the previewed changes')
    return root


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+'\n'


def unique_fields(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON field {key!r}')
        result[key]=value
    return result


def load_book(path):
    data=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique_fields)
    m.validate(data)
    return data


@contextmanager
def directory_lock(path):
    # A directory inode stays put across atomic file replacements.
    fd=os.open(path.parent,os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def save(path, content, *, create=False):
    path=Path(path)
    fd,name=tempfile.mkstemp(dir=path.parent,prefix='.refrain-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if create:
            os.link(name,path)
        else:
            os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)


def perform(args):
    cmd=args.cmd
    path=args.book.resolve()
    if cmd=='new':
        if args.lines is not None:
            if args.seed is not None:
                raise ValueError('--seed is for theme manuscripts')
            if args.title is None:
                raise ValueError('--lines requires --title')
            book=m.make(args.lines.read_text(encoding='utf-8-sig').splitlines(),args.title)
        else:
            book=m.generated(args.theme,args.seed if args.seed is not None else '1',args.title)
        if args.language is not None:
            book['language']=args.language
        m.validate(book)
        save(path,encoded(book),create=True)
        return
    if cmd in ('read','trace','export','proof'):
        book=load_book(path)
        if cmd=='proof':
            save(args.output,workshop.proof(book),create=True)
        elif cmd=='read':
            sys.stdout.write(m.reading(book))
        elif cmd=='trace':
            rows=m.trace(book,args.target)
            if args.json:
                sys.stdout.write(encoded(rows))
            else:
                for row in rows:
                    note=' [locked]' if row['locked'] else ''
                    print(f"{row['position']:>5}  {row['source']:<5}{note}  {row['text']}")
                    v=row['variant']
                    if v:
                        print(f"       variant · {v['why']}\n       based on · {v['against']}\n       mother now · {row['mother']}")
        else:
            render={'text':m.reading,'html':m.printable,'index':lambda b: encoded(m.trace(b))}
            save(args.output,render[args.format](book),create=True)
        return
    with directory_lock(path):
        book=load_book(path)
        if cmd=='collate':
            result=workshop.collate(book,args.sheet.read_text(encoding='utf-8-sig'))
            print(workshop.compare(book,result))
            if args.apply and result!=book:
                save(path,encoded(result))
                print('Saved revised manuscript.')
            return
        if cmd=='edit':
            m.revise(book,args.target,args.text)
        elif cmd=='vary':
            m.vary(book,args.position,args.text,args.why)
        elif cmd=='rejoin':
            if args.position not in book['variants']:
                raise ValueError(f'{args.position} has no local variant')
            del book['variants'][args.position]
        elif cmd in ('lock','unlock'):
            book['lines'][m.source_index(book,args.target)]['locked'] = cmd=='lock'
        elif cmd=='reseed':
            m.reseed(book,args.seed)
        m.validate(book)
        save(path,encoded(book))


if __name__=='__main__':
    try:
        perform(parser().parse_args())
    except (OSError,ValueError) as error:
        print('refrain:',error,file=sys.stderr)
        sys.exit(2)
