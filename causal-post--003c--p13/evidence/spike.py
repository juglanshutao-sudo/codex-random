"""V0 counterexample: arrival order versus vector-delay delivery."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import Broadcast

sim = Broadcast(["A", "B", "C"])
question = sim.post("A", "Question")
sim.receive("B", question)
reply = sim.post("B", "Reply")
arrival = [reply.id, question.id]
outcome, released = sim.receive("C", reply)
assert outcome == "buffered" and not released
print("baseline, deliver on arrival:", arrival)
print("first arrival:", reply.id, "blocked on", sim.missing(sim.nodes["C"], reply))
outcome, released = sim.receive("C", question)
assert released == [question.id, reply.id] and released != arrival
assert sim.receive("C", reply) == ("duplicate-delivered", [])
print("second arrival:", question.id, "released in order:", released)
print("after retry:", sim.nodes["C"].log)
