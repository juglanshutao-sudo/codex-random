"""Analytical tone probe. Compute signed similarity and mono retention independently."""
import math
tone = [math.sin(2 * math.pi * 440 * i / 16000) for i in range(3200)]
for scale in [1, -1, -.1, 0]:
    pairs = [(l, scale*l) for l in tone]
    mid = sum(((l+r)/2)**2 for l,r in pairs)
    stereo = sum((l*l+r*r)/2 for l,r in pairs)
    loss = 10*math.log10(stereo/mid) if mid else math.inf
    dot = sum(l*r for l,r in pairs)
    norm = math.sqrt(sum(l*l for l,r in pairs)*sum(r*r for l,r in pairs))
    print(f"right_gain={scale:4} correlation={dot/norm if norm else None} loss_db={loss:.5f}")
