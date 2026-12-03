"""Rules shared by the browser and terminal editions of Ghost Deposition."""
import random
import re
import string
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

WORDS = frozenset(Path(__file__).with_name("words.txt").read_text().split())
PENALTY = "GHOST"
WITNESSES = {}
for word in sorted(WORDS):
    for end in range(len(word)):
        WITNESSES.setdefault(word[:end], []).append(word)


@lru_cache(None)
def safe_options(prefix):
    return tuple(c for c in string.ascii_uppercase
                 if prefix + c in WITNESSES and prefix + c not in WORDS)


@lru_cache(None)
def wins_clean(prefix):
    """Can the current player force a win using only dictionary continuations?"""
    return any(not wins_clean(prefix + c) for c in safe_options(prefix))


@dataclass
class Match:
    mode: str = "solo"
    rng: random.Random = field(default_factory=random.Random)
    score: list = field(default_factory=lambda: [0, 0])
    turn: int = 0
    rounds: list = field(default_factory=list)
    version: int = 0

    def __post_init__(self):
        if self.mode not in ("solo", "duo"):
            raise ValueError("Choose Solo or Two players.")
        self._open_round()

    def _open_round(self):
        self.rounds.append(dict(starter=self.turn, moves=[], result=None))

    @property
    def current(self):
        return self.rounds[-1]

    @property
    def prefix(self):
        moves = self.current["moves"]
        return moves[-1]["prefix"] if moves else ""

    @property
    def finished(self):
        return max(self.score) == len(PENALTY)

    def _finish_round(self, loser, reason, **details):
        self.score[loser] += 1
        self.current["result"] = dict(loser=loser, reason=reason, score=self.score.copy(), **details)
        self.turn = loser

    def play(self, action, letter="", proof=""):
        if action == "next":
            if self.finished or not self.current["result"]:
                raise ValueError("A new round opens after a round verdict.")
            self._open_round()
        else:
            if self.current["result"]:
                raise ValueError("This round already has a verdict.")
            if action == "challenge":
                if not self.prefix:
                    raise ValueError("Wait for the first letter before challenging.")
                last = self.current["moves"][-1]
                witness = last["proof"]
                valid = witness in WORDS and witness.startswith(self.prefix) and len(witness) > len(self.prefix)
                self._finish_round(self.turn if valid else 1-self.turn,
                                   "proof" if valid else "unsupported", challenger=self.turn, proof=witness)
            elif action == "letter":
                if not isinstance(letter, str) or not re.fullmatch("[a-zA-Z]", letter.strip()):
                    raise ValueError("Enter one letter from A to Z.")
                if not isinstance(proof, str) or not re.fullmatch("[a-zA-Z]{0,32}", proof.strip()):
                    raise ValueError("Use up to 32 English letters for the witness, or leave it blank.")
                fragment = self.prefix + letter.strip().upper()
                self.current["moves"].append(dict(player=self.turn, prefix=fragment, proof=proof.strip().upper()))
                if fragment in WORDS:
                    self._finish_round(self.turn, "terminal")
                else:
                    self.turn = 1-self.turn
            else:
                raise ValueError("Unknown action.")
        self.version += 1

    def computer(self):
        if self.mode != "solo" or self.turn != 1 or self.current["result"]:
            return
        # This policy sees the public fragment only. The judge alone opens a sealed witness.
        prefix = self.prefix
        options = safe_options(prefix)
        if prefix and (prefix not in WITNESSES or self.rng.random() < (0.18 if not options else 0.06)):
            self.play("challenge")
            return
        if not options or (prefix and self.rng.random() < 0.12):
            bluffs = [c for c in string.ascii_uppercase if prefix + c not in WITNESSES and prefix + c not in WORDS]
            if bluffs:
                self.play("letter", self.rng.choice(bluffs))
                return
        forcing = [c for c in options if not wins_clean(prefix + c)]
        letter = self.rng.choice(forcing or options)
        self.play("letter", letter, self.rng.choice(WITNESSES[prefix + letter]))

    def view(self):
        public_rounds = []
        for rnd in self.rounds:
            moves = [{k:v for k,v in move.items() if self.finished or k != "proof"} for move in rnd["moves"]]
            public_rounds.append({**rnd, "moves":moves})
        names = ["You", "The Ghost"] if self.mode == "solo" else ["Player One", "Player Two"]
        return dict(mode=self.mode, names=names, turn=self.turn, score=self.score.copy(),
                    finished=self.finished, rounds=public_rounds, version=self.version,
                    entries=len(WORDS), maxword=max(map(len, WORDS)))
