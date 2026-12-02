"""Check the mathematics of a certificate without invoking the issuing algorithms."""
SCHEMA = "necklace-lex/certificate-1"
ORDERED_SCHEMA = "necklace-lex/certificate-2"


class Invalid(ValueError):
    pass


def require(condition, detail):
    if not condition:
        raise Invalid(detail)


def symbols(word):
    require(isinstance(word, (str, list)), "word must be a string or an array of symbols")
    result = list(word)
    for s in result:
        require(isinstance(s, str) and s != "", "symbols must be nonempty strings")
        s.encode("utf-8")
    return result


class Alphabet:
    """An explicit smallest-to-largest order of complete symbol strings."""

    def __init__(self, values):
        require(type(values) is list, "alphabet must be a JSON array")
        self.values = symbols(values)
        self.ranks = {s: i for i, s in enumerate(self.values)}
        require(len(self.ranks) == len(self.values), "duplicate symbol in alphabet")

    def encode(self, word):
        try:
            return [self.ranks[s] for s in word]
        except KeyError as exc:
            raise Invalid(f"symbol outside alphabet: {exc.args[0]!r}") from None


def record(value):
    require(type(value) is dict and set(value) == {"id", "word"}, "expected exactly id and word")
    require(isinstance(value["id"], str) and value["id"], "id must be a nonempty string")
    value["id"].encode("utf-8")
    return symbols(value["word"])


def is_lyndon(word):
    """Compare the word to each proper suffix using a linear Z-box scan."""
    if not word:
        return False
    z = [0] * len(word)
    left = right = 0
    for pos in range(1, len(word)):
        common = min(z[pos - left], right - pos) if pos < right else 0
        while pos + common < len(word) and word[common] == word[pos + common]:
            common += 1
        z[pos] = common
        if pos + common > right:
            left, right = pos, pos + common
        if pos + common == len(word) or word[common] >= word[pos + common]:
            return False
    return True


def verify(cert, expected_alphabet=None):
    fields = {"schema", "source", "representative", "left_shift", "period", "exponent",
              "orbit_size", "primitive_root", "factor_runs"}
    require(type(cert) is dict, "certificate must be an object")
    schema = cert.get("schema")
    require(schema in (SCHEMA, ORDERED_SCHEMA), "unsupported certificate schema")
    if schema == ORDERED_SCHEMA:
        fields.add("alphabet")
    require(set(cert) == fields, "unexpected certificate fields")
    word = record(cert["source"])
    if expected_alphabet is not None:
        require(cert.get("alphabet") == expected_alphabet.values, "certificate alphabet differs from expected order")
    ordered = Alphabet(cert["alphabet"]).encode(word) if schema == ORDERED_SCHEMA else word
    size = len(word)
    for field in ("left_shift", "period", "exponent", "orbit_size"):
        require(type(cert[field]) is int, f"{field} must be an integer")
    shift, period = cert["left_shift"], cert["period"]
    if not size:
        require((shift, period, cert["exponent"], cert["orbit_size"]) == (0, 0, 0, 1),
                "empty-word convention mismatch")
    else:
        require(1 <= period <= size and size % period == 0, "period must divide word length")
        require(0 <= shift < period, "left_shift must be the first matching offset")
        require(cert["orbit_size"] == period and cert["exponent"] == size // period,
                "period, orbit_size and exponent disagree")
    rep = word[shift:] + word[:shift]
    require(cert["representative"] == rep, "representative differs from stated rotation")
    require(cert["primitive_root"] == word[:period], "incorrect source primitive_root")
    if size:
        # A power of a Lyndon word is least in its rotation orbit. A Lyndon
        # word is primitive, which also certifies true period and earliest tie.
        root = rep[:period]
        canonical_ordered = ordered[shift:] + ordered[:shift]
        require(is_lyndon(canonical_ordered[:period]), "canonical root fails strict Lyndon suffix inequalities")
        require(all(rep[i] == root[i % period] for i in range(period, size)),
                "representative is not a power of its claimed canonical root")
    runs = cert["factor_runs"]
    require(type(runs) is list, "factor_runs must be an array")
    start, previous = 0, None
    for item in runs:
        require(type(item) is list and len(item) == 2
                and all(type(x) is int and x > 0 for x in item), "invalid factor run")
        width, count = item
        end = start + width * count
        require(end <= size, "factor run exceeds source")
        piece = ordered[start:start + width]
        require(is_lyndon(piece), "factor is not Lyndon")
        require(previous is None or previous > piece, "factors must descend between runs")
        require(all(ordered[i] == piece[(i - start) % width] for i in range(start + width, end)),
                "factor run repetitions disagree")
        start, previous = end, piece
    require(start == size, "factorization leaves uncovered symbols")
