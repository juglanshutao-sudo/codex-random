"""Small exhaustive witness prepared before the full route solver."""
from itertools import permutations

standard = (55, 62, 69, 76)
cross = (57, 64, 69, 76)
pitches = (69, 69)
for name, tuning in [('standard', standard), ('cross', cross)]:
    choices = set()
    for s, t in permutations(range(4), 2):
        if abs(s-t) != 1:
            continue
        stops = [pitches[0]-tuning[s], pitches[1]-tuning[t]]
        if not all(0 <= k <= 7 for k in stops):
            continue
        choices.add(tuple(sorted([(4-s, stops[0], standard[s]+stops[0]),
                                  (4-t, stops[1], standard[t]+stops[1])])))
    print(name, 'string/semitone/written-MIDI', sorted(choices))
    assert len(choices) == 1
    for string, offset, written in next(iter(choices)):
        assert written-standard[4-string]+tuning[4-string] == 69
    expected = [69, 69] if name=='standard' else [67,69]
    assert sorted(w for _, _, w in next(iter(choices))) == expected
print('PASS: a single sounding A4 unison requires two string-dependent spellings after retuning.')
