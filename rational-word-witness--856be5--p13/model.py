"""Pair schema, bounded rational arithmetic, and word evaluation."""
import hashlib
import json
import re
from dataclasses import dataclass
from fractions import Fraction

MODEL_BYTES = 1 << 20
PROOF_BYTES = 8 << 20
MAX_STATES, MAX_SYMBOLS, MAX_WORD = 40, 16, 256
INPUT_BITS, COMPUTE_BITS = 512, 2048
DEFAULT_WORK, MAX_WORK = 2_000_000, 20_000_000
Q = Fraction
ZERO = Q(0)
ONE = Q(1)


class Invalid(ValueError):
    pass


class Limited(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def fields(value, names, where):
    require(type(value) is dict and set(value) == set(names),
            f"{where}: expected fields {', '.join(names)}")


def array(value, length, where):
    require(type(value) is list and len(value) == length,
            f"{where}: expected list of length {length}")
    return value


def unique_keys(pairs):
    value = {}
    for key, entry in pairs:
        require(key not in value, f"duplicate JSON key {key!r}")
        value[key] = entry
    return value


def load_json(path, limit):
    with open(path, "rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, f"{path}: exceeds {limit} bytes")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_keys)


def bit_size(x):
    return max(x.numerator.bit_length(), x.denominator.bit_length())


def rational(raw, where, bits=INPUT_BITS):
    if type(raw) is int:
        value = Q(raw)
    elif type(raw) is str and len(raw) <= 2 * bits + 2 and re.fullmatch(
            r"-?[0-9]+(?:/[1-9][0-9]*)?", raw, re.ASCII):
        value = Q(raw)
    else:
        raise Invalid(f"{where}: expected integer or signed 'p/q' with positive denominator")
    require(bit_size(value) <= bits, f"{where}: rational exceeds {bits} bits")
    return value


def vector(raw, length, where, bits=INPUT_BITS):
    return [rational(x, f"{where}[{i}]", bits) for i, x in enumerate(array(raw, length, where))]


class Meter:
    def __init__(self, limit=DEFAULT_WORK):
        self.remaining = limit

    def use(self, n):
        self.remaining -= n
        if self.remaining < 0:
            raise Limited("scalar work budget exceeded")

    @staticmethod
    def checked(value):
        if bit_size(value) > COMPUTE_BITS:
            raise Limited(f"rational arithmetic exceeded {COMPUTE_BITS} bits")
        return value


def axpy(target, factor, row, meter):
    """Accumulate factor * row into target; shorter rows have trailing zeros."""
    if factor:
        meter.use(len(row))
        for j, entry in enumerate(row):
            if entry:
                product = meter.checked(factor * entry)
                target[j] = meter.checked(target[j] + product)


def combination(coeffs, rows, width, meter):
    result = [ZERO] * width
    for factor, row in zip(coeffs, rows):
        axpy(result, factor, row, meter)
    return result


def dot(a, b, meter):
    meter.use(len(a))
    value = ZERO
    for x, y in zip(a, b):
        if x and y:
            value = meter.checked(value + meter.checked(x * y))
    return value


def strings(row):
    return list(map(str, row))


@dataclass
class Machine:
    initial: list
    final: list
    transitions: dict


def machine(raw, alphabet, where):
    fields(raw, ("initial", "final", "transitions"), where)
    require(type(raw["initial"]) is list, f"{where}.initial must be a list")
    n = len(raw["initial"])
    require(1 <= n <= MAX_STATES, f"{where}: state dimension must be in 1..{MAX_STATES}")
    initial = vector(raw["initial"], n, where + ".initial")
    final = vector(raw["final"], n, where + ".final")
    fields(raw["transitions"], alphabet, where + ".transitions")
    transitions = {}
    for a in alphabet:
        label = f"{where}.transitions[{a!r}]"
        rows = array(raw["transitions"][a], n, label)
        transitions[a] = [vector(row, n, f"{label}[{i}]") for i, row in enumerate(rows)]
    return Machine(initial, final, transitions)


class Pair:
    def __init__(self, raw):
        fields(raw, ("alphabet", "left", "right"), "model")
        alphabet = raw["alphabet"]
        require(type(alphabet) is list and len(alphabet) <= MAX_SYMBOLS,
                f"alphabet must be a list of at most {MAX_SYMBOLS} tokens")
        for token in alphabet:
            require(type(token) is str and 1 <= len(token) <= 64 and token.isprintable(),
                    "tokens must be printable strings of 1..64 characters")
        require(len(set(alphabet)) == len(alphabet), "alphabet contains duplicates")
        self.alphabet = alphabet
        self.left, self.right = (machine(raw[name], alphabet, name) for name in ("left", "right"))
        self.cut = len(self.left.initial)
        self.initial = self.left.initial + self.right.initial
        self.final = self.left.final + [-v for v in self.right.final]
        self.width = len(self.initial)
        require(self.width <= MAX_STATES, f"combined state dimension exceeds {MAX_STATES}")
        canonical = {"alphabet": alphabet, "left": vars(self.left), "right": vars(self.right)}
        encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"), default=str)
        self.digest = hashlib.sha256(encoded.encode("ascii")).hexdigest()

    def step(self, row, symbol, meter):
        left = combination(row[:self.cut], self.left.transitions[symbol], self.cut, meter)
        right = combination(row[self.cut:], self.right.transitions[symbol], self.width - self.cut, meter)
        return left + right

    def prepend(self, column, symbol, meter):
        left = [dot(row, column[:self.cut], meter) for row in self.left.transitions[symbol]]
        right = [dot(row, column[self.cut:], meter) for row in self.right.transitions[symbol]]
        return left + right

    def word(self, raw, limit=MAX_WORD):
        require(type(raw) is list and len(raw) <= limit, f"word must be a token list of length <= {limit}")
        for token in raw:
            require(type(token) is str and token in self.alphabet, f"unknown word token {token!r}")
        return raw

    def evaluation(self, word, meter):
        self.word(word)
        row = self.initial
        trace = []
        for symbol in [None, *word]:
            if symbol is not None:
                row = self.step(row, symbol, meter)
            left, right = row[:self.cut], row[self.cut:]
            lv = dot(left, self.left.final, meter)
            rv = dot(right, self.right.final, meter)
            trace.append({"symbol": symbol, "left": strings(left), "right": strings(right),
                          "left_value": str(lv), "right_value": str(rv)})
        return {"left_value": str(lv), "right_value": str(rv),
                "difference": str(meter.checked(lv - rv)), "trace": trace}
