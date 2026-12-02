"""Rejected solved-position mixing, before V3 goal-space blending implementation."""
import math,json
p=[.5,.5];length=math.hypot(*p)
print(json.dumps({'method':'blend_solved_unit_links_rejected','endpoint':p,'length':length,'required_length':1.,'error':abs(1-length)},indent=2))
assert abs(length-1)<1e-9,'Blend end-goal tasks, then solve; blended solved points shorten rigid bones.'
