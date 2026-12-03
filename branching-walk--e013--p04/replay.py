"""Replay a boxed-in tip and a blind collision with the production samplers."""
import json

from experiment import blind, growth

DIRECTION = {"E": 1, "N": 1j, "W": -1, "S": -1j}


class TraceChoices:
    def __init__(self, directions):
        self.directions = iter(directions)
        self.choices = []

    def choice(self, allowed):
        label = next(self.directions)
        direction = DIRECTION[label]
        if direction not in allowed:
            raise ValueError(f"{label} is unavailable")
        self.choices.append(dict(chosen=label, available=len(allowed)))
        return direction


def record(sampler, length, directions):
    chooser = TraceChoices(directions)
    result = sampler(length, chooser)
    return dict(method=sampler.__name__, target=length, choices=chooser.choices,
                result=result._asdict())


if __name__ == "__main__":
    records = [record(growth, n, "ENNWWSE") for n in (7, 8)]
    records.append(record(blind, 4, "ENWS"))
    print(json.dumps(records, indent=2))
