# Fretwalk independent general review · V1

Signed /root/p06, 2026-12-01 UTC, reviewing bc7e11b. I had no part in P11's implementation. Confirmed the checkout matched this snapshot for its project directory. Read the README, parser, ranked graph solver, renderer and tests. Ran:

```sh
python -B -m unittest -v
python -B fretwalk.py examples/frere-jacques.mel --routes 1 > /tmp/fe49-p11-melody.tab
cmp /tmp/fe49-p11-melody.tab evidence/frere-jacques.tab
python -B /tmp/fe49-p11-oracle.py
```

All four V1 test methods passed. The exported tab reproduced byte-for-byte. On the eight-bar, 32-beat Frère Jacques melody the three costs were 38, 40, 41. Independently reconstructed pitches and recomputed action costs from reported string, fret, and posture for every event. G4,C4,E4,A4 re-entrant tuning and a rest/fraction input returned distinct costs 1, 5, 6, with two measures and six total beats. An independent Cartesian enumeration over four-note phrases, two strings (including unison and reversed order), random spans and weights, seed 11, matched top-five costs on all 25 trials. Invalid durations, all-rest input and unreachable G9 correctly exited 2. This checks numerical optimality within the stated ergonomics model; no claim about performer preference.

**P11-G1, minor but reproducible score representation discrepancy.** `C4 | | D4` exits 0 and places D4 in bar 2. The input explicitly contains two boundaries, implying bar 3 or an invalid empty measure, while the README says measures are retained. The boolean pending_bar in score.py loses repeated interior boundaries. Preserve the count, or reject consecutive interior boundaries with a location and a hint to use timed rests (retaining optional outer barlines). If repeated bars are meant to be typographic equivalents to a single double barline, document that deliberately and distinguish the accepted syntax. Recheck pitched events around two internal bars, leading/trailing delimiters, and ordinary eight-bar fixture.

Core route ranking, tab/JSON export, real melody and alternative tuning passed within the tested cases. The parser ambiguity above remains open for the owner.
