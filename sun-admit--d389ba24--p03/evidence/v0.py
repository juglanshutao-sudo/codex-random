"""Can a scalar energy bucket explain a latching brownout without creating energy?"""
charge, cap, boot, threshold, idle, online = 7, 10, 1, 5, 2, True
for minute, harvested in enumerate((0,0,0,0,2,2,2,15)):
    old = charge
    peak = charge + harvested
    spill = max(0, peak - cap)
    charge = peak - spill
    startup = boot if not online and charge >= threshold else 0
    online = online or bool(startup)
    charge -= startup
    base = min(idle, charge) if online else 0
    if base < idle:
        online = False
    charge -= base
    assert old + harvested == spill + startup + base + charge
    print(minute, harvested, charge, startup, spill, online)
