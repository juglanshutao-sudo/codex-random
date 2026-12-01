from itertools import product as words
import random
import unittest

from desk.core import Arc, Machine, compose, run
from desk.language import parse, serialize


def generate(rng, input_chars, output_chars):
    labels = ["q" + str(i) for i in range(rng.randint(1, 4))]

    def output():
        return "".join(rng.choices(output_chars, k=rng.randrange(4)))

    rows = {state: {c: Arc(rng.choice(labels), output()) for c in input_chars
                    if rng.random() < .77} for state in labels}
    finals = {s: output() for s in labels if rng.random() < .67}
    return Machine("test", labels[0], rows, finals)


class Differential(unittest.TestCase):
    def test_generated_partial_machines(self):
        rng = random.Random(137)
        for case in range(120):
            left, right = generate(rng, "ab", "xy"), generate(rng, "xy", "01")
            product, pairs = compose(left, right)
            self.assertEqual(parse(serialize(product, pairs)), product)
            for n in range(6):
                for letters in words("ab", repeat=n):
                    w = "".join(letters)
                    middle = run(left, w).output
                    expected = run(right, middle).output if middle is not None else None
                    self.assertEqual(run(product, w).output, expected, (case, w))
