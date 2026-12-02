"""Independent exterior-action matrices. Materialize only the requested columns."""
from bisect import bisect_left


class ExteriorAction:
    def __init__(self, signature):
        self.signature = signature
        self.columns = {}

    def column(self, i, blade, wedge):
        """Column of epsilon_i (+ contraction_i for geometric multiplication).

        Keys are sorted tuples of basis indices. A monomial matrix has at most
        one nonzero row in any column, including in a degenerate signature.
        """
        key = (i, blade, wedge)
        if key not in self.columns:
            position = bisect_left(blade, i)
            if position < len(blade) and blade[position] == i:
                target = blade[:position] + blade[position+1:]
                coefficient = 0 if wedge else self.signature[i-1]
            else:
                target = blade[:position] + (i,) + blade[position:]
                coefficient = 1
            self.columns[key] = target, (-1)**position * coefficient
        return self.columns[key]

    def act(self, words, vector, wedge=False):
        answer = {}
        for word, weight in words.items():
            for input_blade, coefficient in vector.items():
                column = input_blade
                total = coefficient * weight
                for i in reversed(word):
                    column, factor = self.column(i, column, wedge)
                    total *= factor
                    if not total:
                        break
                if total:
                    answer[column] = answer.get(column, 0) + total
        return {blade: value for blade, value in answer.items() if value}

    def evaluate(self, method, left, right=None):
        if method == "reverse":
            reversed_words = {tuple(reversed(word)): weight for word, weight in left.items()}
            return self.act(reversed_words, {(): 1})
        return self.act(left, right, wedge=(method == "wedge"))
