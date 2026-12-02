"""Small feasibility probe. Times are minutes after 23:00."""
from itertools import product
for quay, press in product((2,5),repeat=2):
    handed=41+quay
    dep=next(t for t in [43,48] if t>=handed)
    filed=dep+6+press
    dep2=next(t for t in [53,59,65] if t>=filed)
    light=dep2+9+2
    print(f'quay {quay} min / press {press} min: quay {handed}, transfer {dep}, proof {filed}, lamp {light} ->', 'all three' if filed<=55 and light<=69 else 'a deadline missed')
assert 41+2==43 and 43+6+2<=53 and 53+9+2<=69
assert 41+5>43 and 48+6+2>55
assert 43+6+5>53 and 59+9+2>69
