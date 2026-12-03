"""Two-world baseline, kept independent of the production evaluator."""
import json

worlds = {"D", "L"}
lit = {"L"}
def ignorance(model):
    return model if model - lit else set()

together = lit & ignorance(worlds)
after_first = worlds & lit
sequential = after_first & ignorance(after_first)
only_second = ignorance(worlds)
assert together == {"L"} and not sequential and only_second == worlds
print(json.dumps(dict(together=sorted(together),
                      sequential_second_honest="L" in sequential,
                      second_alone=sorted(only_second)), indent=2))
