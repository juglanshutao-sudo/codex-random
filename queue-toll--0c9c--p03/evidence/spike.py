"""Single decision; both lines have a busy server. Observe lengths (3, 1)."""
for left_remaining, right_remaining in [(4, 1), (2, 20)]:
    ahead_duration, walk = 2, 3
    stay = left_remaining + ahead_duration
    move = max(walk, right_remaining)
    print(f"visible=(3,1) walk={walk} stay={stay} move={move} delta={move-stay:+}")
