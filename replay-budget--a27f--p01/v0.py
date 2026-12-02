"""Hand-worked baseline and a central-difference check."""
from engine import INITIAL, execute, periodic, reference, static_actions

weights = [1, 8, 2, 1, 3, 1]
eps = 1e-6
fd = (reference(weights, INITIAL + eps)[0] - reference(weights, INITIAL - eps)[0]) / (2 * eps)
for slots, expected in [(0, 48), (1, 15), (5, 0)]:
    cuts = periodic(len(weights), slots)
    run = execute(weights, slots, static_actions(len(weights), cuts))
    assert reference(weights) == (run.loss, run.gradient)
    assert run.replay == expected and abs(fd - run.gradient) < 1e-8
    print(f"B={slots} cuts={cuts} replay={run.replay} peak={run.peak} gradient={run.gradient:.12f} fd={fd:.12f}")
