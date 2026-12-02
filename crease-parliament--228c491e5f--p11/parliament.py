"""Crease Parliament. Physical piles are signed ticket IDs, top to bottom."""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

MAX_WIDTH = 12
SYMBOLS = "OX."
LESSONS = {
    "contact": ("First contact", ("OX","O."), (),
                "Find the two front faces that touch. Score one Circle vote."),
    "hinge": ("The double hinge", ("XO","O.","O.","XO"), (),
              "Try L2. It creates two seams. Who receives each vote?"),
    "minority": ("The minority whip", ("XX","..","XX","X.","O.","OO","XO"), ("L2",),
                 "Square to move after Circle folded L2. Only one reply forces a Square majority."),
    "swing": ("The casting vote", (".X",".O",".O","O.","XO","XO",".X",".O"), (),
              "Circle to move. Can you guarantee a majority? Compare R2 with R3."),
}


def opening(cards):
    return tuple((i+1,) for i in range(len(cards)))


def actions(width):
    return tuple(f"{side}{k}" for k in range(1,width//2+1) for side in ("L","R"))


def fold(row, move):
    if move not in actions(len(row)):
        raise ValueError(f"illegal fold {move!r} at width {len(row)}; legal: {' '.join(actions(len(row))) or 'none'}")
    k = int(move[1:])
    leftward_view = row if move[0] == "L" else row[::-1]
    landing = list(leftward_view[k:])
    contacts = []
    for offset, pile in enumerate(reversed(leftward_view[:k])):
        contacts.append((pile[0], landing[offset][0]))
        landing[offset] = tuple(-sheet for sheet in reversed(pile)) + landing[offset]
    return tuple(landing if move[0] == "L" else landing[::-1]), tuple(contacts)


def surface(cards, signed_id):
    return cards[abs(signed_id)-1][int(signed_id < 0)]


def awards(cards, contacts):
    marks = [surface(cards, a) for a,b in contacts if surface(cards,a)==surface(cards,b)]
    return marks.count("O"), marks.count("X")


def count_layers(cards, row):
    """Audit all physical seams without looking at stored history."""
    circles = squares = 0
    for pile in row:
        oriented = [cards[abs(n)-1] if n>0 else cards[abs(n)-1][::-1] for n in pile]
        for upper, lower in zip(oriented, oriented[1:]):
            seam = upper[1]+lower[0]
            circles += seam == "OO"
            squares += seam == "XX"
    return circles, squares


def terminal_result(game, forecast=None):
    """Adjudicate the physical stack, then check the roll call and optional solver forecast."""
    if len(game.row)!=1:
        raise ValueError("unfinished sitting has no terminal result")
    ids=sorted(abs(n) for n in game.row[0])
    if ids!=list(range(1,len(game.cards)+1)):
        raise RuntimeError("terminal stack has missing or repeated tickets")
    circles,squares=count_layers(game.cards,game.row)
    if (circles,squares)!=game.score:
        raise RuntimeError("terminal layers disagree with roll call")
    if forecast is not None and circles-squares!=forecast:
        raise RuntimeError("terminal layers disagree with solver forecast")
    return circles,squares


def exposed(cards,row):
    return tuple((surface(cards, pile[0]), surface(cards,-pile[-1])) for pile in row)


def fold_surfaces(row, move):
    k = int(move[1:])
    work = row if move[0]=="L" else row[::-1]
    landing = list(work[k:])
    margin = 0
    for i, (top,bottom) in enumerate(reversed(work[:k])):
        fixed,base = landing[i]
        if fixed == top:
            margin += (top=="O") - (top=="X")
        landing[i] = (bottom,base)
    return tuple(landing if move[0]=="L" else landing[::-1]), margin


@lru_cache(maxsize=65536)
def future(row, circle):
    if len(row)==1:
        return 0
    # Reversing the whole strip exchanges L and R but preserves all outcomes.
    if row[::-1] < row:
        return future(row[::-1], circle)
    values = []
    for move in actions(len(row)):
        next_row, gain = fold_surfaces(row, move)
        values.append(gain+future(next_row, not circle))
    return (max if circle else min)(values)


class Game:
    def __init__(self, cards):
        if not isinstance(cards,(list,tuple)) or not 1 <= len(cards) <= MAX_WIDTH:
            raise ValueError(f"strip must contain 1 to {MAX_WIDTH} tickets")
        if any(not isinstance(card,str) or not re.fullmatch(r"[OX.]{2}",card) for card in cards):
            raise ValueError("each ticket needs front and back marks from O, X, .")
        self.cards = tuple(cards)
        self.row = opening(cards)
        self.moves = []
        self.score = (0,0)

    @property
    def circle(self):
        return len(self.moves)%2==0

    def play(self, move):
        next_row, contacts = fold(self.row, move)
        circles, squares = awards(self.cards, contacts)
        self.row = next_row
        self.score = self.score[0]+circles, self.score[1]+squares
        self.moves.append(move)
        return contacts

    def options(self):
        row = exposed(self.cards,self.row)
        base = self.score[0]-self.score[1]
        values = {}
        for move in actions(len(row)):
            next_row,gain = fold_surfaces(row,move)
            values[move] = base + gain + future(next_row,not self.circle)
        return values

    def best(self):
        values = self.options()
        if not values:
            raise ValueError("session finished")
        return (max if self.circle else min)(values, key=values.get)


def deal(seed, width):
    if not 1<=width<=MAX_WIDTH:
        raise ValueError(f"width must be 1 to {MAX_WIDTH}")
    # SHA-256 byte rejection makes the printed integer seed portable and the three marks equiprobable.
    prefix = f"crease/v1/{seed}/".encode("ascii")
    marks = []
    block = 0
    while len(marks)<width*2:
        digest = hashlib.sha256(prefix+str(block).encode("ascii")).digest()
        marks.extend(SYMBOLS[b%3] for b in digest if b < 255)
        block += 1
    return tuple("".join(marks[i:i+2]) for i in range(0,width*2,2))


def save(game, path):
    path = Path(path)
    data = {"format":"crease-parliament/1","cards":game.cards,"moves":game.moves}
    text = json.dumps(data,indent=2,ensure_ascii=False)+"\n"
    with tempfile.NamedTemporaryFile("w",dir=path.parent,encoding="utf-8",delete=False) as temp:
        name=temp.name
        try:
            temp.write(text)
        except BaseException:
            os.unlink(name)
            raise
    try:
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data,dict) or set(data)!={"format","cards","moves"} or data["format"]!="crease-parliament/1":
        raise ValueError("expected a crease-parliament/1 record with cards and moves")
    game = Game(data["cards"])
    if not isinstance(data["moves"],list) or len(data["moves"]) >= len(game.cards):
        raise ValueError("invalid move list")
    for turn,move in enumerate(data["moves"],1):
        try:
            game.play(move)
        except ValueError as exc:
            raise ValueError(f"turn {turn}: {exc}") from exc
    return game
