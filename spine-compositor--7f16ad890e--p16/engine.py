"""Ordered central words for 50% and 100% mesostics."""
import re
import unicodedata
from dataclasses import dataclass

JOINERS = {"'", "’", "-"}


def word_character(char):
    return char.isalpha() or unicodedata.category(char).startswith("M")


@dataclass(frozen=True)
class Word:
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class Hit:
    word: int
    pos: int
    ways: int


class NoSolution(ValueError):
    pass


def tokenize(source):
    words = []
    i = 0
    while i < len(source):
        if not word_character(source[i]):
            i += 1
            continue
        start = i
        i += 1
        while i < len(source):
            if word_character(source[i]):
                i += 1
            elif source[i] in JOINERS and i+1 < len(source) and word_character(source[i+1]):
                i += 2
            else:
                break
        value = source[start:i]
        if value.replace("’", "'").isascii():
            words.append(Word(start, i, value))
    return words


def clean_spine(value):
    letters = "".join(value.split())
    if not re.fullmatch(r"[A-Za-z]{1,128}", letters):
        raise ValueError("spine must be 1–128 English letters; spaces are optional")
    return letters.upper()


def forbidden(previous, current, rule):
    return {current.lower(), previous.lower()} if rule == 100 else {current.lower()}


def clear(fragment, banned):
    return banned.isdisjoint(fragment.lower())


class Score:
    """Layered path counts; siblings always follow their source order."""

    def __init__(self, source, spine, rule):
        self.spine = clean_spine(spine)
        if rule not in (50, 100):
            raise ValueError("rule must be 50 or 100")
        self.rule = rule
        self.words = tokenize(source)
        self.layers = []
        for i, letter in enumerate(self.spine.lower()):
            previous = self.layers[-1] if i else []
            banned = forbidden(self.spine[i-1], letter, rule) if i else set()
            donors = iter(h for h in previous
                          if clear(self.words[h.word].text[h.pos + 1:], banned))
            donor = next(donors, None)
            total = 0 if i else 1
            layer = []
            matches = 0
            for wi, word in enumerate(self.words):
                while donor is not None and donor.word < wi:
                    total += donor.ways
                    donor = next(donors, None)
                for pos, char in enumerate(word.text.lower()):
                    if char == letter:
                        matches += 1
                        if total and clear(word.text[:pos], banned):
                            layer.append(Hit(wi, pos, total))
            if not layer:
                reason = ("no source occurrence" if matches == 0 else
                          "all occurrences exhausted by source order or the forbidden-letter rule")
                raise NoSolution(f"line {i+1}/{len(self.spine)} ({letter.upper()}): {reason}; "
                                 f"longest feasible prefix {self.spine[:i] or '(empty)'}")
            self.layers.append(layer)
        self.count = sum(h.ways for h in self.layers[-1])

    def edition(self, rank):
        if not 1 <= rank <= self.count:
            raise ValueError(f"edition must be within 1..{self.count}")
        path = []
        child = None
        for i in reversed(range(len(self.layers))):
            for h in self.layers[i]:
                word = self.words[h.word]
                if child is not None:
                    banned = forbidden(self.spine[i], self.spine[i+1], self.rule)
                    if h.word >= child.word or not clear(word.text[h.pos+1:], banned):
                        continue
                if rank > h.ways:
                    rank -= h.ways
                    continue
                path.append({"start": word.start, "end": word.end,
                             "anchor": word.start + h.pos})
                child = h
                break
        return list(reversed(path))
