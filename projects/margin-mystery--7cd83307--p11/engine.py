"""Finite models, exact budget search, evidence certificates and replay rules."""
from dataclasses import dataclass
from functools import cache
from hashlib import sha256
from itertools import combinations, permutations
import re


class RuleError(ValueError):
    pass


def valid_seed(seed):
    if not isinstance(seed, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", seed):
        raise RuleError("Use a case seed of 1–64 letters, digits, dots, dashes or underscores.")
    return seed


@dataclass(frozen=True)
class Question:
    craft: str
    letters: str

    def answers_yes(self, order):
        p = [order.index(x) for x in self.letters]
        if self.craft == "ink":
            return p[0] < p[1]
        if self.craft == "seam":
            return abs(p[0] - p[1]) == 1
        return min(p[0], p[2]) < p[1] < max(p[0], p[2])

    def __str__(self):
        return f"{self.craft} {self.letters}"


class Bench:
    def __init__(self, size):
        self.letters = "ABCDE"[:size]
        self.orders = tuple("".join(p) for p in permutations(self.letters))
        self.all = (1 << len(self.orders)) - 1
        self.budget = (len(self.orders) - 1).bit_length()
        self.questions = []
        for craft in ("ink", "seam"):
            self.questions.extend(Question(craft, "".join(p)) for p in combinations(self.letters, 2))
        self.questions.extend(Question("fold", a + b + c)
                              for a, b, c in permutations(self.letters, 3) if a < c)

    def question(self, craft, letters):
        if craft not in ("ink", "seam", "fold"):
            raise RuleError("Choose ink, seam or fold. Type help for the witness list.")
        count = 3 if craft == "fold" else 2
        if (len(letters) != count or len(set(letters)) != count
                or any(x not in self.letters for x in letters)):
            raise RuleError(f"{craft} needs {count} different letters from {self.letters}.")
        return Question(craft, letters)

    @cache
    def mask(self, q):
        return sum(1 << i for i, order in enumerate(self.orders) if q.answers_yes(order))

    @cache
    def plan(self, worlds, remaining):
        """Return (reachable, next question). Every recommendation covers both answers."""
        size = worlds.bit_count()
        if size <= 1:
            return True, None
        if remaining == 0 or size > 1 << remaining:
            return False, None
        options = []
        for idx, q in enumerate(self.questions):
            yes = worlds & self.mask(q)
            no = worlds ^ yes
            if yes and no:
                options.append((max(yes.bit_count(), no.bit_count()), idx, q, yes, no))
        for worst, _, q, yes, no in sorted(options):
            if worst > 1 << (remaining - 1):
                break
            if self.plan(yes, remaining - 1)[0] and self.plan(no, remaining - 1)[0]:
                return True, q
        return False, None

    def readings(self, worlds):
        return [p for i, p in enumerate(self.orders) if worlds & (1 << i)]


@cache
def bench(mode):
    if mode not in ("apprentice", "binder"):
        raise RuleError("Choose apprentice (4 folios) or binder (5 folios).")
    return Bench(4 if mode == "apprentice" else 5)


class Case:
    def __init__(self, seed, mode):
        self.seed = valid_seed(seed)
        self.mode = mode
        self.bench = bench(mode)
        digest = sha256(f"marginalia.1/{mode}/{seed}".encode()).digest()
        self.edition = digest[0] % 3
        self.secret = self.bench.orders[int.from_bytes(digest[1:], "big") % len(self.bench.orders)]
        self.worlds = self.bench.all
        self.entries = []
        self.binding = None

    @property
    def left(self):
        return self.bench.budget - len(self.entries)

    def ask(self, q):
        if self.binding is not None:
            raise RuleError("This binding is sealed.")
        if self.left == 0:
            raise RuleError("The witnesses have left. Use bind and file your reading.")
        mask = self.bench.mask(q)
        yes, no = self.worlds & mask, self.worlds & ~mask
        if not yes or not no:
            raise RuleError("The ledger already settles that question. No interview spent.")
        answer = q.answers_yes(self.secret)
        self.worlds = yes if answer else no
        self.entries.append((q, answer))
        return answer

    def bind(self, order):
        if self.binding is not None:
            raise RuleError("This binding is sealed.")
        if sorted(order) != sorted(self.bench.letters):
            raise RuleError("Bind every folio exactly once, from cover to colophon.")
        self.binding = order

    def proof(self):
        count = self.worlds.bit_count()
        if self.binding is None:
            return dict(status="open", consistent_orders=count)
        kept = [self.bench.mask(q) if yes else self.bench.all ^ self.bench.mask(q)
                for q, yes in self.entries]
        # Shortest subset that reproduces the whole ledger's residual model set.
        for length in range(len(kept) + 1):
            for indices in combinations(range(len(kept)), length):
                mask = self.bench.all
                for i in indices:
                    mask &= kept[i]
                if mask == self.worlds:
                    break
            else:
                continue
            break
        status = "misbound" if self.binding != self.secret else "certified" if count == 1 else "unproven"
        first_conflict = next((i for i, (q, yes) in enumerate(self.entries, 1)
                               if q.answers_yes(self.binding) != yes), None)
        alternative = self.secret if status == "misbound" else next(
            (order for order in self.bench.readings(self.worlds) if order != self.binding), None)
        necessity = []
        if count == 1:
            for removed in indices:
                reduced = self.bench.all
                for other in indices:
                    if other != removed:
                        reduced &= kept[other]
                example = next(p for p in self.bench.readings(reduced) if p != self.secret)
                necessity.append(dict(omit_entry=removed + 1, admitted_order=example))

        comparison = None
        if status != "certified":
            rival = self.secret if status == "misbound" else alternative
            if first_conflict:
                q = self.entries[first_conflict - 1][0]
            else:
                # Both readings survived. Prefer a discriminator that splits the
                # entire remaining field as evenly as possible.
                options = [q for q in self.bench.questions
                           if q.answers_yes(self.binding) != q.answers_yes(rival)]
                q = min(options, key=lambda q: abs(2 * (self.worlds & self.bench.mask(q)).bit_count() - count))
            comparison = dict(witness=q.craft, folios=q.letters, filed_entry=first_conflict,
                              submitted=self.binding, submitted_yes=q.answers_yes(self.binding),
                              comparison=rival, comparison_yes=q.answers_yes(rival))
        return dict(status=status, binding=self.binding, original=self.secret,
                    consistent_orders=count, minimum_entry_numbers=[i + 1 for i in indices],
                    first_conflict=first_conflict, alternative=alternative,
                    distinguishing_interview=comparison, proof_without_each_entry=necessity)

    def record(self):
        return dict(format="marginalia/1", seed=self.seed, mode=self.mode,
                    interviews=[dict(witness=q.craft, folios=q.letters, yes=yes)
                                for q, yes in self.entries], binding=self.binding)

    @classmethod
    def restore(cls, data):
        fields = {"format", "seed", "mode", "interviews", "binding"}
        if not isinstance(data, dict) or set(data) != fields or data["format"] != "marginalia/1":
            raise RuleError("Unrecognized or incomplete marginalia/1 replay.")
        case = cls(data["seed"], data["mode"]) if isinstance(data["mode"], str) else None
        if case is None or not isinstance(data["interviews"], list) or len(data["interviews"]) > case.left:
            raise RuleError("Invalid mode or interview list.")
        for idx, entry in enumerate(data["interviews"], 1):
            if (not isinstance(entry, dict) or set(entry) != {"witness", "folios", "yes"}
                    or not isinstance(entry["witness"], str) or not isinstance(entry["folios"], str)
                    or type(entry["yes"]) is not bool):
                raise RuleError(f"Malformed entry {idx}.")
            q = case.bench.question(entry["witness"], entry["folios"])
            if case.ask(q) != entry["yes"]:
                raise RuleError(f"Entry {idx} contradicts this seed's testimony.")
        if data["binding"] is not None:
            if not isinstance(data["binding"], str):
                raise RuleError("Malformed binding.")
            case.bind(data["binding"])
        return case
