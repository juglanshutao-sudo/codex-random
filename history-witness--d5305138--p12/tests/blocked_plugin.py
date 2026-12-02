from history_witness.models import Model

class Blocked(Model):
    def transitions(self, state, op):
        while True:
            pass

def make_model():
    return Blocked()
