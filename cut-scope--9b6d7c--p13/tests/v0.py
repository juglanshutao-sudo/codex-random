"""An isolated candidate-stack experiment; no parser or V1 code."""
import csv
import sys

def probe(scope, postcondition):
    pending = ["pick.gold"]
    boundary = len(pending)
    pending.extend(["first.other", "color.blue"])
    base = boundary if scope == "invocation" else 0
    deleted = list(reversed(pending[base:]))
    del pending[base:]
    answers = ["red"] if postcondition else []
    answers.extend(item.split(".")[1] for item in reversed(pending))
    return deleted, pending, answers

if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["scope", "after_cut", "removed_top_first", "kept", "answers", "matches_hand"])
    for postcondition in (True, False):
        expected = ["red", "gold"] if postcondition else ["gold"]
        for scope in ("whole_stack", "invocation"):
            deleted, kept, answers = probe(scope, postcondition)
            writer.writerow([scope, "success" if postcondition else "failure",
                             "|".join(deleted), "|".join(kept), "|".join(answers), answers == expected])
            assert (answers == expected) == (scope == "invocation")
