"""Two-branch sizing spike, independent of the production parser and emitter."""
left = right = 2
states = []
while True:
    near = left + right + 125
    far = near + 1 + 130
    deltas = near - left, far - (left + right)
    states.append((left, right, near, far, deltas))
    updates = max(left, 2 + (deltas[0] > 127)), max(right, 2 + (deltas[1] > 127))
    if (left, right) == updates:
        break
    left, right = updates
assert states == [(2, 2, 129, 260, (127, 256)),
                  (2, 3, 130, 261, (128, 256)),
                  (3, 3, 131, 262, (128, 256))]
print("round left_bytes right_bytes near_pc far_pc left_delta right_delta")
for stage, (left, right, near, far, (dl, dr)) in enumerate(states, 1):
    print(stage, left, right, near, far, dl, dr)
