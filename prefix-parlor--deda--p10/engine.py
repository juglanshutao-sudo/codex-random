"""Pure, deterministic rules. Ada receives a separate, incomplete lexicon."""
from pathlib import Path
from hashlib import sha256
import re

def digest(text):
    return sha256(text.encode('utf-8')).hexdigest()

def read_words():
    lines = Path(__file__).with_name('lexicon.txt').read_text().splitlines()
    return sorted(w for line in lines if not line.startswith('#') for w in line.split())

WORDS = read_words()
EDITION = digest(' '.join(WORDS))[:16]
NAMES = ('You', 'Ada')

class Book:
    def __init__(self, words):
        self.words = {w for w in words if len(w) >= 4}
        self.edges = {}
        self.proofs = {}
        for word in sorted(self.words, key=lambda w: (len(w), w)):
            for i, letter in enumerate(word):
                p = word[:i]
                self.edges.setdefault(p, set()).add(letter)
                self.proofs.setdefault(p, word)
        self.values = {}

    def winning(self, prefix):
        """Is there a non-bluff move forcing a win? Terminal children lose."""
        if prefix not in self.values:
            self.values[prefix] = any(
                prefix + c not in self.words and not self.winning(prefix + c)
                for c in self.edges.get(prefix, ()))
        return self.values[prefix]

HOUSE = Book(WORDS)

class Guest:
    def __init__(self, seed):
        self.seed = seed
        self.memory = Book(w for w in WORDS if int(digest(f'card/{seed}/{w}')[:8], 16) % 100 < 42)

    def choose(self, prefix, round_no, proof=False):
        book = self.memory
        ticket = digest(f'act/{self.seed}/{round_no}/{prefix}')
        if proof:
            word = book.proofs.get(prefix)
            if word:
                return 'prove ' + word, 'Found a longer word in my notebook.'
            return 'fold', 'No matching proof in my notebook.'
        if prefix and prefix not in book.edges:
            return 'challenge', 'No longer entry in my notebook; the house may know one.'
        options = sorted(book.edges.get(prefix, ()))
        winning = [c for c in options if prefix+c not in book.words and not book.winning(prefix+c)]
        safe = [c for c in options if prefix+c not in book.words]
        if winning:
            pool, reason = winning, 'My notebook predicts a forced finish for the other seat.'
        elif prefix and int(ticket[8:16], 16) % 3 == 0:
            pool = sorted(set('aeioulrnstd') - set(options))
            if pool:
                return pool[int(ticket[:8],16) % len(pool)], 'No forcing line in my notebook. I tried a bluff.'
            pool, reason = safe or options, 'Kept the fragment going.'
        elif safe:
            pool, reason = safe, 'My notebook has a continuation, but no forced win.'
        else:
            pool, reason = options, 'Every remembered letter closes a word.'
        return pool[int(ticket[:8], 16) % len(pool)], reason

class Match:
    def __init__(self, seed, seats='solo'):
        if type(seed) is not int or not 0 <= seed < 2**32:
            raise ValueError('Seed must be an integer from 0 to 4294967295.')
        if seats not in ('solo','duo'):
            raise ValueError('Unknown seating mode.')
        self.seed, self.seats = seed, seats
        self.names = NAMES if seats == 'solo' else ('Seat A','Seat B')
        self.guest = Guest(seed) if seats == 'solo' else None
        self.number = 1
        self.score = [0, 0]
        self.prefix = ''
        self.turn = 0
        self.phase = 'play'
        self.events = []
        self.commands = []

    def log(self, actor, action, why=''):
        self.events.append((self.number, self.names[actor], action, self.prefix, why))

    def point(self, winner, reason):
        self.score[winner] += 1
        self.log(winner, f'won • {self.score[0]} / {self.score[1]}', reason)
        self.phase = 'over' if self.score[winner] == 3 else 'interval'

    def apply(self, action, why=''):
        who = self.turn
        if self.phase == 'interval' and action == 'next':
            self.number += 1
            self.prefix, self.turn, self.phase = '', (self.number-1)%2, 'play'
            return
        if self.phase in ('interval','over'):
            raise ValueError('The round is sealed. Review it or start the next round.')
        if self.phase == 'proof':
            if action == 'fold':
                self.log(who, 'fold', why)
                self.point(1-who, 'The last writer withdrew the claim.')
                return
            if not re.fullmatch(r'prove [a-z]{1,32}', action):
                raise ValueError('Enter prove WORD (one English word), or fold.')
            word = action[6:]
            valid = word in HOUSE.words and word.startswith(self.prefix) and len(word)>len(self.prefix)
            self.log(who, action, why)
            if valid:
                self.point(who, f'{word.upper()} is a longer house word starting with {self.prefix.upper()}.')
            elif word not in HOUSE.words:
                self.point(1-who, f'{word.upper()} is absent from the 4+ letter house list.')
            else:
                self.point(1-who, f'{word.upper()} does not extend {self.prefix.upper()}.')
            return
        if action == 'challenge':
            if not self.prefix:
                raise ValueError('Play the opening letter before challenging.')
            self.log(who, action, why)
            self.phase, self.turn = 'proof', 1-who
            return
        if not re.fullmatch('[a-z]', action):
            raise ValueError('Enter one letter A–Z, or challenge the previous letter.')
        if len(self.prefix) >= 32:
            raise ValueError('The 32-letter rack is full. Challenge the last writer.')
        self.prefix += action
        self.log(who,'+ '+action.upper(),why)
        if self.prefix in HOUSE.words:
            self.point(1-who,f'{self.names[who]} set {self.prefix.upper()}, a complete house word.')
        else:
            self.turn = 1-who

    def input(self, action):
        action = ' '.join(action.lower().split())
        self.apply(action)
        self.commands.append(action)
        if self.guest:
            while self.turn == 1 and self.phase in ('play','proof'):
                cmd, why = self.guest.choose(self.prefix, self.number, self.phase == 'proof')
                self.apply(cmd, why)

    def record(self):
        return dict(format='prefix-parlor/1', edition=EDITION, seed=self.seed,
                    seats=self.seats, commands=self.commands.copy())

    @classmethod
    def restore(cls, doc):
        if not isinstance(doc, dict) or doc.get('format') != 'prefix-parlor/1' or doc.get('edition') != EDITION:
            raise ValueError('Unknown receipt format or dictionary edition.')
        commands = doc.get('commands')
        if not isinstance(commands, list) or len(commands)>400 or not all(isinstance(c,str) and len(c)<=40 for c in commands):
            raise ValueError('Invalid move list in receipt.')
        game = cls(doc.get('seed'), doc.get('seats'))
        for i, cmd in enumerate(commands, 1):
            try:
                game.input(cmd)
            except ValueError as e:
                raise ValueError(f'Invalid receipt move {i}: {e}') from e
        return game
