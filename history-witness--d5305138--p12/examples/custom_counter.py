"""Runnable trusted extension example: atomic add returns the previous value."""
from history_witness.models import Model, Transition, fields
from history_witness.history import HistoryError


class Counter(Model):
    def initial(self, value):
        if type(value) is not int:
            raise HistoryError("counter initial must be an integer")
        return value

    def validate(self, op):
        if op.name != "add":
            raise HistoryError("counter supports add only")
        fields(op, ("delta",))
        if type(op.args["delta"]) is not int:
            raise HistoryError("delta must be an integer")

    def transitions(self, state, op):
        yield Transition(state + op.args["delta"], state)


def make_model():
    return Counter()
