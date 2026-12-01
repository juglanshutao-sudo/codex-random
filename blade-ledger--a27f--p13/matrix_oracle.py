"""Sparse creation/contraction matrices on the exterior algebra. No product-table imports."""
from itertools import combinations


class ExteriorAction:
    def __init__(self, signature):
        self.signature = signature
        basis = tuple(range(1, len(signature)+1))
        self.columns = [blade for grade in range(len(basis)+1)
                        for blade in combinations(basis, grade)]
        self.index = {blade: i for i, blade in enumerate(self.columns)}
        self.matrices = {}

    def generator(self, i, wedge):
        """A monomial matrix stored as one (row, weight) pair per column."""
        key = (i, wedge)
        if key not in self.matrices:
            entries = []
            for blade in self.columns:
                if i in blade:
                    pos = blade.index(i)
                    coefficient = 0 if wedge else self.signature[i-1]
                    target = blade[:pos] + blade[pos+1:]
                else:
                    target = tuple(sorted((*blade, i)))
                    pos = target.index(i)
                    coefficient = 1
                entries.append((self.index[target], (-1)**pos * coefficient))
            self.matrices[key] = entries
        return self.matrices[key]

    def act(self, words, vector, wedge=False):
        answer = {}
        for word, weight in words.items():
            for input_blade, coefficient in vector.items():
                column = self.index[input_blade]
                total = coefficient * weight
                for i in reversed(word):
                    column, factor = self.generator(i, wedge)[column]
                    total *= factor
                    if not total:
                        break
                if total:
                    target = self.columns[column]
                    answer[target] = answer.get(target, 0) + total
        return {blade: weight for blade, weight in answer.items() if weight}

    def evaluate(self, method, left, right=None):
        if method == "reverse":
            reversed_words = {tuple(reversed(word)): weight for word, weight in left.items()}
            return self.act(reversed_words, {(): 1})
        return self.act(left, right, wedge=(method == "wedge"))
