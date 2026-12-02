"""Check handover ordering before building the full shift."""
from itertools import product
# Two dispatch opportunities, one trunk. Connecting the supply line unlocks a reply.
def shift(actions):
    active = None
    delivered = []
    for minute in range(3):
        if active and active[0] == minute:
            delivered.append(active[1])
            active = None
        if minute == 2:
            break
        act = actions[minute]
        if active or not act or (act == 'reply' and 'supply' not in delivered):
            continue
        if act not in delivered:
            active = (minute + 1, act)
    return delivered
for moves in [('supply','reply'),('social','reply')]:
    print(moves, shift(moves))
assert shift(('supply','reply')) == ['supply','reply']
assert shift(('social','reply')) == ['social']
