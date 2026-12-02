"""Check proofs by inequalities and descending paths; independent of the generator."""
import json
import math
import os
import tempfile
from pathlib import Path

FORMAT = "residue-mint/apery-1"
MAX_RESIDUES = 1_000_000


def checked(data):
    fields = {"format", "coins", "gcd", "modulus", "minima", "parent_coin"}
    if type(data) is not dict or set(data) != fields or data["format"] != FORMAT:
        raise ValueError("unknown certificate format or fields")
    coins = data["coins"]
    if (type(coins) is not list or not coins
            or any(type(c) is not int or c < 1 for c in coins)
            or coins != sorted(set(coins))):
        raise ValueError("coins must be distinct increasing positive integers")
    scale = math.gcd(*coins)
    m = coins[0] // scale
    if (type(data["gcd"]) is not int or data["gcd"] != scale or
            type(data["modulus"]) is not int or data["modulus"] != m):
        raise ValueError("scale or modulus disagrees with coins")
    if m > MAX_RESIDUES:
        raise ValueError(f"modulus exceeds supported {MAX_RESIDUES} residues")
    weights = {c // scale for c in coins}
    labels, parents = data["minima"], data["parent_coin"]
    if any(type(column) is not list or len(column) != m for column in (labels, parents)):
        raise ValueError("expected one minimum and parent per residue")
    if any(type(v) is not int or v < 0 or v % m != r for r, v in enumerate(labels)):
        raise ValueError("invalid residue label")
    if labels[0] != 0 or parents[0] is not None:
        raise ValueError("root must have label zero and null parent")
    for r, v in enumerate(labels):
        w = parents[r]
        if r and (type(w) is not int or w not in weights or labels[(r-w) % m] + w != v):
            raise ValueError(f"no tight predecessor at residue {r}")
        for w in weights:
            if labels[(r+w) % m] > v + w:
                raise ValueError(f"triangle inequality fails at residue {r}, weight {w}")
    return data


def load(path):
    return checked(json.loads(Path(path).read_text(encoding="utf-8")))

def save(data, path):
    """Publish in one rename, preserving an existing certificate on write failure."""
    path = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=f".{path.name}.", delete=False) as output:
            temporary = Path(output.name)
            json.dump(data, output, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
