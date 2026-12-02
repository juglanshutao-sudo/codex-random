"""Minimal original arithmetic witness, coordinates in mm."""
for history in ('LR','RL'):
    x, y = 65, 19
    holes = sorted([(100-x,y),(x,y),(200-x,y)])
    print(history, holes, 'face', history[-1]+'-', 'address_match',history[-1]=='R')
