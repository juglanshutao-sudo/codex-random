#!/usr/bin/env python3
"""Interactive letterpress table. All gameplay runs locally."""
import argparse
import json
import os
import secrets
import shutil
import sys
import tempfile
import textwrap
from pathlib import Path
from engine import Match, HOUSE
from lesson import comparison

def save(game, path):
    path = Path(path).expanduser()
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf-8') as f:
        name = f.name
        try:
            json.dump(game.record(), f, indent=2)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            Path(name).unlink(missing_ok=True)
            raise
    try:
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)

def load(path):
    with Path(path).expanduser().open('rb') as f:
        raw = f.read(32769)
    if len(raw) > 32768:
        raise ValueError('Receipt is too large.')
    return Match.restore(json.loads(raw))

def replay(game, n=None):
    for no in range(1, game.number+1):
        if n is not None and n != no:
            continue
        yield f'ROUND {no:02}    opener: {game.names[(no-1)%2]}'
        for idx, (_, actor, action, fragment, why) in enumerate((e for e in game.events if e[0]==no), 1):
            yield f' {idx:>2}. {actor:<6} {action:<14} {fragment.upper()}'
            if why:
                yield '     '+why
        yield ''

def study(prefix):
    prefix = prefix.lower()
    if prefix and (not prefix.isascii() or not prefix.isalpha() or len(prefix)>32):
        raise ValueError('Study an English letter fragment up to 32 letters.')
    if prefix in HOUSE.words:
        return [f'{prefix.upper()} already closes the round.']
    if prefix not in HOUSE.edges:
        return [f'No house word extends {prefix.upper()}.']
    result = [f'HOUSE PROOF    {prefix.upper() or "(open rack)"}',
              'Letter • play with full dictionary knowledge, assuming no bluffs']
    for letter in sorted(HOUSE.edges[prefix]):
        p = prefix+letter
        if p in HOUSE.words:
            detail='closes the round; writer loses'
        else:
            detail = ('forces a win' if not HOUSE.winning(p) else 'opponent can force a win')
            detail += '  /  witness '+HOUSE.proofs[p].upper()
        result.append(f'  {letter.upper()}   {detail}')
    return result

class Table:
    def __init__(self, plain=False):
        self.tty = sys.stdout.isatty() and os.environ.get('TERM','') not in ('','dumb')
        self.color = self.tty and not plain and 'NO_COLOR' not in os.environ

    def ink(self, s, color):
        return f'\033[{color}m{s}\033[0m' if self.color else s

    @property
    def width(self):
        return min(78, max(18, shutil.get_terminal_size((76,24)).columns-2))

    def readout(self, lines, tone='0'):
        for line in lines:
            for part in textwrap.wrap(line, self.width, replace_whitespace=False,
                                      break_long_words=False, break_on_hyphens=False) or ['']:
                print(self.ink(part,tone))

    def show(self, game, message=''):
        width = self.width
        if self.tty:
            print('\033[H\033[2J', end='')
        bar = self.ink('─'*width,'38;5;66')
        def line(s, tone='0'):
            for chunk in textwrap.wrap(s, width, replace_whitespace=False) or ['']:
                print(self.ink(chunk,tone))
        line('P R E F I X   P A R L O R','1;38;5;223')
        if width >= 56:
            line(f'Half-word letterpress   /   edition 01   /   seed {game.seed}','38;5;109')
        else:
            line(f'edition 01   /   seed {game.seed}','38;5;109')
        print(bar)
        if width >= 56:
            line(f'ROUND {game.number:02}     {game.names[0]}  {game.score[0]}    /    {game.score[1]}  {game.names[1]}     •  first to 3')
        else:
            line(f'ROUND {game.number:02}   /   first to 3')
            line(f'{game.names[0]}  {game.score[0]}    /    {game.score[1]}  {game.names[1]}')
        print()
        rack = ' '.join(game.prefix.upper()) + ' _' if game.prefix else '_'
        line('   '+rack,'1;38;5;222')
        print()
        events = [e for e in game.events if e[0]==game.number]
        for _,actor,action,_,why in events[-3:]:
            line(f'{actor}  {action}','38;5;151')
            if action.startswith('won') and why:
                line(why)
        print(bar)
        if game.phase == 'play':
            line(f'{game.names[game.turn]} to set one letter. Closing a 4+ letter house word loses.')
            line('Enter A–Z'+('  /  challenge' if game.prefix else '')+'  /  rules  /  help','1;38;5;215')
        elif game.phase == 'proof':
            line(f'{game.names[game.turn]}, give a longer house word beginning {game.prefix.upper()}.')
            line('prove WORD  /  fold    •    A wrong word costs the point.','1;38;5;215')
        elif game.phase == 'interval':
            line('Round sealed. Type replay to read its moves and verdict.')
            line('next  /  replay  /  compare  /  study PREFIX  /  save FILE','1;38;5;215')
        else:
            line(f'{game.names[game.score.index(3)]} won the match. The receipt is ready.')
            line('replay all   Read every round and verdict.','1;38;5;215')
            line('compare   Inspect a turning point.','1;38;5;215')
            line('save FILE  /  rematch  /  quit','1;38;5;215')
        if message:
            line(message, '1;38;5;213')
        sys.stdout.flush()

RULES = [
    'THE HOUSE RULES',
    'A match goes to the first seat with three points. Seats alternate as opener.',
    'Add one English letter to the right. The writer of a listed word of 4+ letters loses, even if it can grow farther.',
    'Bluffs are legal. Challenge the last writer instead of adding a letter. The writer must prove a longer house word or fold. A valid proof wins the point; a wrong proof or fold gives it to the challenger.',
    'Only the bundled lexicon.txt settles a word. Three-letter entries never close a round. At 32 letters the next move must be a challenge.',
    'Ada consults a seed-specific notebook containing about 42% of the house list. She sometimes bluffs. See her decision notes with replay after a round.',
]
HELP = [
    'TABLE COMMANDS',
    'A–Z        set one letter and pass the turn',
    'challenge  ask the last writer for proof',
    'prove WORD give one word when challenged; fold concedes',
    'next       begin the next round',
    'replay     read this sealed round; replay N selects a round; replay all reads the full match after it ends',
    'compare    inspect a sealed turning point; compare 1 4 selects round 1, replay move 4',
    'study PRE  compare continuations between rounds',
    'save FILE  write a portable receipt (replaces that path)',
    'rematch    fresh seed after a completed match',
    'restart yes   start over with the same seed, clearing this table',
    'rules / help / table / quit',
]

def main():
    p = argparse.ArgumentParser(description='Prefix Parlor • an offline Ghost table')
    p.add_argument('--seed', type=int, help='repeatable unsigned 32-bit seed')
    p.add_argument('--duo', action='store_true', help='two local human seats')
    p.add_argument('--load', metavar='FILE', help='resume a receipt')
    p.add_argument('--save', metavar='FILE', help='autosave accepted moves to this receipt')
    p.add_argument('--replay', metavar='FILE', help='print a receipt and exit')
    p.add_argument('--study', metavar='PREFIX', help='inspect a house prefix and exit')
    p.add_argument('--plain', action='store_true', help='omit ANSI colors')
    args = p.parse_args()
    if sum(x is not None for x in (args.replay,args.study,args.load))>1:
        p.error('choose one of --replay, --study or --load')
    if args.load and (args.seed is not None or args.duo):
        p.error('a receipt supplies its own seed and seating')
    if args.study is not None:
        print('\n'.join(study(args.study)))
        return
    if args.replay:
        print('\n'.join(replay(load(args.replay))))
        return
    try:
        import readline  # native line editing and command history, where available
    except ImportError:
        pass
    g = load(args.load) if args.load else Match(args.seed if args.seed is not None else secrets.randbits(32),'duo' if args.duo else 'solo')
    ui = Table(args.plain)
    ui.show(g)
    while True:
        try:
            prompt = {'play':'letter', 'proof':'proof', 'interval':'round', 'over':'match'}[g.phase]
            raw = input(prompt+' › ').strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not raw:
            continue
        cmd, _, arg = raw.partition(' ')
        cmd, arg = cmd.lower(), arg.strip()
        if cmd in ('quit','exit') and not arg:
            break
        try:
            if cmd == 'compare':
                lines = comparison(g,arg)
                if ui.tty:
                    print('\033[H\033[2J',end='')
                print(ui.ink('P R E F I X   P A R L O R','1;38;5;223'))
                print(ui.ink('Move comparison','38;5;109'))
                for line in lines:
                    if line.startswith(('PLAYED', 'ALTERNATIVE')):
                        ui.readout([line], '1;38;5;222')
                    elif line.startswith('ROUND'):
                        ui.readout([line], '38;5;151')
                    else:
                        ui.readout([line])
                print()
                ui.readout(['table   Return to the match.'])
                continue
            if cmd in ('help','rules','replay','study'):
                if cmd in ('study','replay') and g.phase in ('play','proof'):
                    if cmd == 'study' or not arg or not arg.isdecimal() or int(arg)>=g.number:
                        raise ValueError('Seal this round first. Earlier rounds use replay N.')
                if cmd in ('help','rules'):
                    lines = HELP if cmd=='help' else RULES
                elif cmd=='study':
                    lines = study(arg)
                else:
                    if arg.lower() == 'all':
                        if g.phase != 'over':
                            raise ValueError('Finish the match first, or enter replay N for a sealed round.')
                        n = None
                    else:
                        n = int(arg) if arg.isdecimal() else g.number if not arg else 0
                    if n is not None and not 1<=n<=g.number:
                        raise ValueError('Enter a recorded round number.')
                    lines = list(replay(g,n))
                print()
                ui.readout(lines)
                print()
                continue
            if cmd=='save':
                if not arg:
                    raise ValueError('Use save FILE, for example save game.json.')
                save(g,arg)
                ui.show(g,f'Saved receipt to {arg}.')
                continue
            if cmd=='table' and not arg:
                ui.show(g)
                continue
            if cmd=='rematch' and not arg:
                if g.phase!='over':
                    raise ValueError('Finish this match, or use restart yes.')
                g=Match(secrets.randbits(32),g.seats)
            elif cmd=='restart':
                if arg!='yes':
                    raise ValueError('Enter restart yes to clear this table and replay its seed.')
                g=Match(g.seed,g.seats)
            else:
                g.input(raw)
            if args.save:
                try:
                    save(g,args.save)
                except OSError as e:
                    ui.show(g,f'Move accepted; autosave failed: {e}. Use save FILE to retry.')
                    continue
            ui.show(g)
        except (OSError, ValueError) as e:
            ui.show(g, str(e))

if __name__=='__main__':
    try:
        main()
    except (OSError, ValueError, RecursionError) as err:
        print(f'Prefix Parlor: {err}',file=sys.stderr)
        sys.exit(2)
