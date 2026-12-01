"""Unicode-normalized phrase matching and multiset character-trigram Dice ranking."""
import unicodedata
from collections import Counter


def normalize(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    return ' '.join(text.split())


def script_without_spaces(char):
    n = ord(char)
    return (0x3400 <= n <= 0x9fff or 0x20000 <= n <= 0x323af
            or 0x3040 <= n <= 0x30ff or 0xac00 <= n <= 0xd7af)


def lexical(char):
    return not script_without_spaces(char) and (char.isalnum() or char == '_'
                                               or unicodedata.category(char).startswith('M'))


def phrase_at(text, query):
    start = text.find(query)
    while start != -1:
        end = start + len(query)
        left = start == 0 or not (lexical(text[start - 1]) and lexical(query[0]))
        right = end == len(text) or not (lexical(text[end]) and lexical(query[-1]))
        if left and right:
            return True
        start = text.find(query, start + 1)
    return False


def grams(text):
    # Sentinels are outside the string alphabet, including U+0000.
    seq = [None, None, *text, None, None]
    return Counter(zip(seq, seq[1:], seq[2:]))


class Matcher:
    def __init__(self, query, mode, threshold):
        self.query = normalize(query)
        if not self.query:
            raise ValueError('query must contain visible text')
        self.mode = mode
        self.threshold = threshold
        self.query_grams = grams(self.query)

    def rank(self, value):
        text = normalize(value)
        if text == self.query:
            return 3, 1.0, 0, 'exact'
        if self.mode != 'fuzzy' and phrase_at(text, self.query):
            return 2, 1.0, -(len(text) - len(self.query)), 'phrase'
        if self.mode == 'phrase':
            return None
        overlap = sum((self.query_grams & grams(text)).values())
        score = 2 * overlap / (len(text) + len(self.query) + 4)
        if score >= self.threshold:
            return 1, score, -abs(len(text) - len(self.query)), 'fuzzy'
        return None
