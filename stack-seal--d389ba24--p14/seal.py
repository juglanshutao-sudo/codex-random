"""Stack Seal: infer and execute a small typed concatenative language."""
import argparse
import json
import operator
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from effects import Cell, Mismatch, instance, signature, unify, var, walk


@dataclass(frozen=True)
class Token:
    word: str
    line: int
    col: int

    def error(self, explanation):
        return ValueError(f'{self.line}:{self.col}: {self.word}: {explanation}')


@dataclass(frozen=True)
class Branch:
    token: Token
    yes: list
    no: list


def tokens(text):
    for lineno, line in enumerate(text.splitlines(), 1):
        for match in re.finditer(r'#[^\n]*|[:;]|[^\s:;#]+', line):
            word = match[0]
            if not word.startswith('#'):
                yield Token(word, lineno, match.start() + 1)


def parse(source):
    stream = iter(tokens(source))
    definitions = {}
    main = []
    reserved = {'if', 'else', 'end', ':', ';', 'true', 'false'} | BUILTINS.keys()

    def item(tok):
        if tok.word == 'if':
            yes = block(tok, 'else')
            no = block(tok, 'end')
            return Branch(tok, yes, no)
        if tok.word in {':', ';', 'else', 'end'}:
            raise tok.error('unexpected delimiter')
        return tok

    def block(start, terminator):
        items = []
        for tok in stream:
            if tok.word == terminator:
                return items
            items.append(item(tok))
        raise start.error('missing ' + terminator)

    for tok in stream:
        if tok.word == ':':
            if main:
                raise tok.error('definitions must precede the entry sequence')
            name = next(stream, None)
            if not name or not re.fullmatch(r'[a-z][a-z0-9-]*', name.word):
                raise tok.error('expected word name')
            if name.word in reserved or name.word in definitions:
                raise name.error('reserved or duplicate name')
            definitions[name.word] = block(tok, ';')
        else:
            main.append(item(tok))
    return definitions, main


def effect(inputs, outputs):
    row = var('row')
    names = {}

    def build(words):
        result = row
        for word in words.split():
            if word.islower():
                if word not in names:
                    names[word] = var()
                word = names[word]
            result = Cell(result, word)
        return result

    return build(inputs), build(outputs)


BUILTINS = {
    'dup': effect('a', 'a a'), 'swap': effect('a b', 'b a'),
    'over': effect('a b', 'a b a'), 'drop': effect('a', ''),
    '+': effect('Int Int', 'Int'), '-': effect('Int Int', 'Int'),
    '*': effect('Int Int', 'Int'), '<': effect('Int Int', 'Bool'),
    '=': effect('a a', 'Bool'), 'not': effect('Bool', 'Bool'),
}


def literal(word):
    if re.fullmatch(r'-?[0-9]+', word):
        return int(word), 'Int'
    if word in ('true', 'false'):
        return word == 'true', 'Bool'
    return None


def infer(body, words, trace=None, scope="entry"):
    start = var('row')
    substitutions = {}

    def sequence(nodes, state, path):
        for node in nodes:
            tok = node.token if isinstance(node, Branch) else node
            before = state
            try:
                if isinstance(node, Branch):
                    rest = var('row')
                    unify(state, Cell(rest, 'Bool'), substitutions)
                    yes = sequence(node.yes, rest, path + '/then')
                    no = sequence(node.no, rest, path + '/else')
                    try:
                        unify(yes, no, substitutions)
                    except Mismatch as exc:
                        exits = signature((walk(yes, substitutions), walk(no, substitutions)))
                        raise tok.error(f'{exc}; branch exits (then -- else): {exits}') from None
                    state = yes
                elif (lit := literal(tok.word)) is not None:
                    state = Cell(state, lit[1])
                elif tok.word in words:
                    input_row, output_row = instance(words[tok.word])
                    unify(input_row, state, substitutions)
                    state = output_row
                else:
                    raise tok.error('unknown word; definitions must precede use')
            except Mismatch as exc:
                raise tok.error(str(exc)) from None
            if trace is not None:
                transition = signature((walk(before, substitutions), walk(state, substitutions)))
                trace.append(dict(scope=scope, path=path, line=tok.line, column=tok.col,
                                  word=tok.word, transition=transition))
        return state

    end = sequence(body, start, "body")
    return walk(start, substitutions), walk(end, substitutions)


def compile_source(source, trace=None):
    definitions, main = parse(source)
    words = dict(BUILTINS)
    for name, body in definitions.items():
        words[name] = infer(body, words, trace, name)
    return definitions, main, words, infer(main, words, trace)


def execute(definitions, main, entry_effect, values, limit=100_000):
    if not isinstance(values, list) or any(type(v) not in (int, bool) for v in values):
        raise ValueError('input must be a JSON array of integers or booleans')
    stack = values.copy()
    row = 'empty'
    for value in stack:
        row = Cell(row, 'Bool' if type(value) is bool else 'Int')
    try:
        unify(instance(entry_effect)[0], row, {})
    except Mismatch:
        raise ValueError('input does not satisfy ' + signature(entry_effect)) from None

    frames = [iter(main)]
    ops = {'+':operator.add, '-':operator.sub, '*':operator.mul,
           '<':operator.lt, '=':operator.eq}
    steps = 0
    while frames:
        node = next(frames[-1], None)
        if node is None:
            frames.pop()
            continue
        steps += 1
        tok = node.token if isinstance(node, Branch) else node
        if steps > limit:
            raise tok.error('execution step limit reached')
        if isinstance(node, Branch):
            frames.append(iter(node.yes if stack.pop() else node.no))
        elif tok.word in definitions:
            frames.append(iter(definitions[tok.word]))
        elif (lit := literal(tok.word)) is not None:
            stack.append(lit[0])
        elif tok.word == 'dup':
            stack.append(stack[-1])
        elif tok.word == 'drop':
            stack.pop()
        elif tok.word == 'swap':
            stack[-2], stack[-1] = stack[-1], stack[-2]
        elif tok.word == 'over':
            stack.append(stack[-2])
        elif tok.word == 'not':
            stack.append(not stack.pop())
        else:
            b, a = stack.pop(), stack.pop()
            stack.append(ops[tok.word](a, b))
    return stack


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['check', 'trace', 'run'])
    parser.add_argument('source', type=Path)
    parser.add_argument('--input', default='[]', help='bottom-to-top JSON array')
    parser.add_argument('--steps', default=100_000, type=int)
    args = parser.parse_args()
    try:
        trace = [] if args.mode == 'trace' else None
        defs, main, types, entry = compile_source(args.source.read_text(encoding='utf8'), trace)
        if args.mode == 'check':
            for name in defs:
                print(f'{name}: {signature(types[name])}')
            print('entry:', signature(entry))
        elif args.mode == 'trace':
            print(json.dumps({'steps': trace, 'contracts': {
                name: signature(types[name]) for name in defs}, 'entry': signature(entry)},
                ensure_ascii=False, indent=2))
        else:
            values = json.loads(args.input)
            print(json.dumps(execute(defs, main, entry, values, args.steps)))
    except (ValueError, OSError, RecursionError) as error:
        print(f'{args.source}: {error}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(cli())
