"""Read the bundled unmodified Plain TeX US pattern table for comparison."""
from pathlib import Path
import re

from hyphen_model import decode, normalized

PATTERNS = Path(__file__).resolve().parent / "data" / "hyphen.tex"


class PlainPatterns:
    def __init__(self):
        text = re.sub(r"%[^\n]*", "", PATTERNS.read_text(encoding="ascii"))
        patterns = re.search(r"\\patterns\{([^}]*)\}", text).group(1).split()
        self.trie = {}
        for pattern in patterns:
            node = self.trie
            values = [0]
            for char in pattern:
                if char.isdigit():
                    values[-1] = int(char)
                else:
                    node = node.setdefault(char, {})
                    values.append(0)
            node["!"] = values
        entries = re.search(r"\\hyphenation\{([^}]*)\}", text).group(1).split()
        self.exceptions = dict(map(decode, entries))

    def positions(self, word):
        word = normalized(word)
        if word in self.exceptions:
            return self.exceptions[word]
        padded = "." + word + "."
        votes = [0] * (len(padded) + 1)
        for start in range(len(padded)):
            node = self.trie
            for char in padded[start:]:
                if char not in node:
                    break
                node = node[char]
                for j, weight in enumerate(node.get("!", ())):
                    votes[start+j] = max(votes[start+j], weight)
        return {i for i in range(1, len(word)) if votes[i+1] % 2}
