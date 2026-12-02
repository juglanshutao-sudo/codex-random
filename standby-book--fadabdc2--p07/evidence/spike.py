"""Hand-check the timing representation before implementing CSV or reports."""
# Each time is (manual-clock identity, elapsed milliseconds).
def add(clock, delay):
    return clock[0], clock[1] + delay

go = ('show', 0)
second = add(go, 1000)       # Continue after one second, while A waits.
first_action = add(go, 3000)
third = add(second, 2000)    # B follows its own two-second action.
fourth = ('actor-crosses', 0)
fifth = add(fourth, 250)
assert second[1] < first_action[1] and third == first_action
assert fourth[0] == fifth[0] != third[0]
print('A action', first_action, '| B trigger', second, '| C trigger', third)
print('D manual', fourth, '| E trigger', fifth)
