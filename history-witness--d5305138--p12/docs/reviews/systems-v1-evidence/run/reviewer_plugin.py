from pathlib import Path
import os
from history_witness.models import Model,Transition
from history_witness.history import HistoryError
Path(os.environ["REVIEW_PLUGIN_MARKER"]).write_text("factory module imported")
class Choice(Model):
 def validate(self,op):
  if op.name not in ("choose","read") or op.args: raise HistoryError("unsupported operation")
 def transitions(self,state,op):
  if op.name=="choose":
   yield Transition(1,"picked")
   yield Transition(2,"picked")
  else: yield Transition(state,state)
def make_model(): return Choice()
