"""A total finite interpretation of the worksheet's signature, for checked certificates."""
from syntax import Problem, tokenize

class FiniteModel:
    def __init__(self, problem, classes):
        self.domain = sorted(set(classes))
        self.default = self.domain[0]
        self.signature = {}
        self.rows = {}
        for i, (symbol, args) in enumerate(problem.nodes):
            self.signature[symbol] = len(args)
            self.rows[symbol, tuple(classes[j] for j in args)] = classes[i]

    def evaluate(self, expression):
        probe = Problem()
        root = probe.term(tokenize(expression))
        values = []
        for symbol, args in probe.nodes:
            if symbol not in self.signature:
                raise ValueError(f"symbol outside worksheet signature: {symbol}")
            if len(args) != self.signature[symbol]:
                raise ValueError(f"{symbol} expects {self.signature[symbol]} argument(s)")
            key = (symbol, tuple(values[i] for i in args))
            values.append(self.rows.get(key, self.default))
        return values[root]

    def describe(self):
        rows = ["Domain: " + ", ".join(map(str, self.domain))]
        for (symbol, args), value in sorted(self.rows.items()):
            indices = ", ".join(map(str, args))
            app = symbol + (f"({indices})" if args else "")
            rows.append(f"  {app} -> {value}")
        rows.append(f"  otherwise -> {self.default} (every omitted argument tuple)")
        return "\n".join(rows)
