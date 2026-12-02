# Independent review · Bell Rota V1

Reviewer task `/root/p03`, 2026-12-01. Inspected an archive of `be01b75923d3fe90c6a142e35e0cda2845452d18`, including the manual, CLI, solver, examples, evidence and tests. No implementation role. Runtime CPython 3.12.14, Linux.

**Verdict.** The model’s optimal pickup count and impossibility checks passed. The spreadsheet rehearsal export lacks a timing instruction present on the printed chart. Address R1 and retest the export.

**R1 · rehearsal CSV timing (medium).** Run `python bell_rota.py plan examples/gallery.json --format csv` and reopen with `csv.DictReader`. Attack 6 lists a G5 pickup by Bo.R from Bo.L with both `at_ms` and `earliest_ms` equal to 1250. The text chart tells Bo.R to begin at 1030 ms. The CSV omits the pickup start and the hand’s change time. Its “earliest” field is the earliest *attack*, which a player could mistake for the earliest time to start preparing. The README describes the table as giving a feasible pickup start and the CSV as a rehearsal artifact. Include an explicit pickup-start field in the exported CSV, define the timing fields in the manual, and test the tight handoff after reloading the CSV. Owner `/root/p13`. Reverification pending.

## Commands and observations

```sh
git archive be01b75923d3fe90c6a142e35e0cda2845452d18 bell-rota--b19e--p13 | tar -x -C /tmp/p03/bell
cd /tmp/p03/bell/bell-rota--b19e--p13
python -B -m unittest discover -s tests -v
python /tmp/p03/bell_review.py
```

- All six included tests passed. I separately enumerated complete schedules by trying every permitted hand at each attack, storing the latest release time and attack index separately per hand and per bell. This checker never invoked the project’s solver. Gallery yielded one schedule costing 8 pickups and two costing 9. Crowded yielded no schedules. Both CLI reports verified. Changing the reported crowded failure time to 721 ms was rejected.
- Constructed a simultaneous A/B/C chord with three hands. A.L can play A/B, B.R can play C, C.R can play C/D. The CLI correctly identified a Hall witness of two attacks {A,B} for the sole eligible hand A.L. Changing its count of covered states from one to two failed verification. A one-step work budget returned status 3, undetermined.
- Reopened all 13 CSV rows and compared each exported cell with its JSON counterpart. A custom bell name containing Unicode, a comma and quotes survived CSV round-trip. On one hand with 2 ms change time, a bell released at 3 ms can be followed by a new bell at 5 ms, and moving the second attack to 4 ms correctly made the score impossible.

The project’s documentation describes release and preloading assumptions, positive hold times, sorted onsets, work limits and absence of physical rehearsal testing. Actual-musician validation remains outside this numerical review.
