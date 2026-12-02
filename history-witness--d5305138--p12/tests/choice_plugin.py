"""Finite nondeterministic model used to probe branch/certificate state identity."""
from history_witness.models import Model, Transition, fields
from history_witness.history import HistoryError

class Choice(Model):
    def validate(self, op):
        if op.name not in ("choose", "read"):
            raise HistoryError("unknown choice operation")
        fields(op, ())

    def transitions(self, state, op):
        if op.name == "choose":
            yield Transition(1, "chosen")
            yield Transition(2, "chosen")
        else:
            yield Transition(state, state)

def make_model():
    return Choice()
