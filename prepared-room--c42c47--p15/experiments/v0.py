"""Frozen two-participant prototype. Crash the coordinator at either write cut."""
import json


def run(decision_flushed):
    participants = {name: ["PREPARED"] for name in ("A", "B")}
    coordinator = ["BEGIN"]
    votes = {"A", "B"}
    if decision_flushed and votes == set(participants):
        coordinator.append("COMMIT")
    local_cut = list(participants["A"])
    pre_crash = list(coordinator)
    votes.clear()
    if coordinator[-1] == "BEGIN":
        coordinator.append("ABORT")
    participants["A"].append(coordinator[-1])
    return dict(cut="after decision append" if decision_flushed else "before decision append",
                a_at_cut=local_cut, coordinator_at_cut=pre_crash,
                recovered_vote_cache=sorted(votes), a_after_recovery=participants["A"][-1])


if __name__ == "__main__":
    print(json.dumps([run(True), run(False)], indent=2))
