"""V0: construct two continuations from one setup; reject immediate ko."""
import json
from rules import Fault, Position

base = Position.empty(5, 5).setup({"AB": ["bc", "dc", "cd"], "AW": ["bb", "db", "ca", "cc"]})
take, captures = base.play("B", "cb")
hold, _ = base.play("B", "")
assert take.rows() == ["..O..", ".OXO.", ".X.X.", "..X..", "....."]
assert hold.board == base.board and captures == ["cc"]
try:
    take.play("W", "cc")
except Fault as error:
    assert error.code == "simple_ko"
else:
    raise AssertionError("ko accepted")
after_pass, _ = take.play("W", "")
elsewhere, _ = after_pass.play("B", "ee")
recapture, taken_back = elsewhere.play("W", "cc")
assert taken_back == ["cb"] and recapture.taken_white == 1
print(json.dumps(dict(initial=base.rows(), capture=take.rows(), taken=captures,
                      pass_sibling=hold.rows(), immediate="simple_ko",
                      later_recapture=recapture.rows(), taken_back=taken_back), indent=2))
