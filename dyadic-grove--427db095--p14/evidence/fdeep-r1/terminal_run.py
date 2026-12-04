"""Replay the ticket's CLI paths in real PTYs. Requires pexpect on POSIX."""
import json
import os
from pathlib import Path
import shlex
import shutil
import sys
from tempfile import TemporaryDirectory

import pexpect

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1] / 'cli.py'
RULES = ('Blue cuts a B edge, Red cuts an R edge.',
         'all edges with no path to the ground fall.',
         'If your turn starts with no legal cut, you lose.')


def require(output, *phrases):
    for phrase in phrases:
        if phrase not in output:
            raise AssertionError(f'Missing {phrase!r} in\n{output}')


def board(output):
    return output[output.index('DYADIC GROVE   /   move '):]


class Terminal:
    def __init__(self, cwd, *args):
        print('$ python -B "$CLI" ' + shlex.join(args))
        self.process = pexpect.spawn(sys.executable, ['-B', str(CLI), *args], cwd=str(cwd),
                                     env=dict(os.environ, NO_COLOR='1', TERM='dumb', COLUMNS='78',
                                              LC_ALL='C', PYTHONUTF8='1', PYTHON_COLORS='0'),
                                     encoding='utf-8', dimensions=(30, 78), timeout=10)
        self.process.delaybeforesend = 0

    def read(self, end):
        self.process.expect_exact(end)
        output = self.process.before.replace('\r\n', '\n')
        print(output, end='')
        if end is pexpect.EOF:
            self.process.close()
            if self.process.exitstatus != 0:
                raise AssertionError(f'CLI exited with status {self.process.exitstatus}')
        else:
            print(end, end='')
        return output

    def command(self, cmd, *expected):
        self.process.sendline(cmd)
        output = self.read(pexpect.EOF if cmd == 'quit' else 'grove> ')
        require(output, *expected)
        return output


def run(cwd, *args):
    return Terminal(cwd, *args).read(pexpect.EOF)


def walkthrough(cwd):
    shutil.copyfile(HERE / 'fork.grove', cwd / 'fork.grove')
    require(run(cwd, '--help'), 'play a board or resume a verified save')
    require(run(cwd, 'play', '--help'), 'opening player for a new game')
    game = Terminal(cwd, 'play', 'fork.grove')
    opening = game.read('grove> ')
    require(opening, *RULES, 'move 0', 'Value 1 ', 'cut trunk  |  cut bud')
    game.command('help', *RULES, 'reset B|R')
    game.command('workshop', 'play SAVE', 'balance BASE REF OUT')
    game.command('cut leaf', 'leaf is not a live BLUE edge')
    assert board(game.command('board')) == board(opening)
    game.command('hint', 'Try cut bud -> 1/2. Wins with perfect play.')
    assert board(game.command('board')) == board(opening)
    game.command('cut bud', 'BLUE cut bud  /  1 -> 1/2', 'Fell: none', 'RED to move')
    saved = board(game.command('cut leaf', 'RED cut leaf  /  1/2 -> 1', 'BLUE to move', '  cut trunk\n'))
    game.command('save checkpoint.match', 'Saved checkpoint.match')
    history = game.command('replay', 'Opening 1  /  BLUE first', 'Verified 2 moves.')
    history = history[history.index('Opening 1'):]
    game.command('quit')

    # The save must carry its own graph. Remove the input before either new process opens it.
    (cwd / 'fork.grove').unlink()
    assert run(cwd, 'replay', 'checkpoint.match') == history
    other = Terminal(cwd, 'play', 'checkpoint.match')
    assert board(other.read('grove> ')) == saved
    require(other.command('replay'), history)
    other.command('cut trunk', 'BLUE cut trunk  /  1 -> 0', 'RED has no cut. BLUE wins.')
    other.command('reset R', 'move 0', 'Value 1 ', 'RED to move', '  cut leaf\n')
    other.command('cut leaf', 'RED cut leaf  /  1 -> 2', 'BLUE to move')
    other.command('cut trunk', 'BLUE cut trunk  /  2 -> 0', 'Fell: bud', 'RED has no cut. BLUE wins.')
    other.command('replay', 'Opening 1  /  RED first', 'Verified 2 moves.')
    other.command('quit')

    shutil.copyfile(HERE / 'fork.grove', cwd / 'fork.grove')
    require(run(cwd, 'make', '0', 'bare.grove'), '(empty)   /   value 0')
    result = run(cwd, 'balance', 'fork.grove', 'bare.grove', 'zero.grove')
    assert json.loads(result) == {'base': '1', 'target': '0', 'correction': '-1',
                                  'ground_up': 'R', 'verified_result': '0'}
    require(run(cwd, 'show', 'zero.grove'), 'Value 0  |  side to move loses')
    zero = Terminal(cwd, 'play', 'zero.grove')
    require(zero.read('grove> '), 'Value 0 ', 'BLUE to move', 'cut c1e1  |  cut c1e2')
    zero.command('hint', 'Try cut c1e2 -> -1/2. No forced win from here.')
    zero.command('cut c1e1', 'BLUE cut c1e1  /  0 -> -1', 'Fell: c1e2, c1e3', 'RED to move')
    zero.command('cut c2e1', 'RED cut c2e1  /  -1 -> 0', 'BLUE has no cut. RED wins.')
    zero.command('replay', 'Opening 0  /  BLUE first', 'Verified 2 moves.')
    zero.command('reset R', 'move 0', 'Value 0 ', 'RED to move')
    zero.command('cut c1e3', 'RED cut c1e3  /  0 -> 1', 'BLUE to move')
    zero.command('hint', 'Try cut c1e2 -> 0. Wins with perfect play.')
    zero.command('cut c1e2', 'BLUE cut c1e2  /  1 -> 0', 'RED to move')
    zero.command('cut c2e1', 'RED cut c2e1  /  0 -> 1', 'BLUE to move')
    zero.command('cut c1e1', 'BLUE cut c1e1  /  1 -> 0', 'RED has no cut. BLUE wins.')
    zero.command('replay', 'Opening 0  /  RED first', 'Verified 4 moves.')
    zero.command('quit')
    assert json.loads((cwd / 'checkpoint.match').read_text()) == json.loads(
        (HERE / 'windows' / 'checkpoint.match').read_text())


if __name__ == '__main__':
    with TemporaryDirectory() as scratch:
        walkthrough(Path(scratch))
