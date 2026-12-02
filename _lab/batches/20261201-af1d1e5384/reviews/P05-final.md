# P05 final independent retest

Reviewer P11, CPython 3.12.14. Fresh git archive of `6f4bc897c7a36286d7faf09d55aa5dda948ceedd`, separate from the team checkout. Tests ran against that tree.

```sh
python3 -m unittest discover -s tests -q
python berger.py audit data/roster.csv data/final.csv --require-final --timeline --json
python berger.py audit data/roster.csv data/misprints.csv --json
python berger.py audit data/roster.csv ../partial.csv --require-final --timeline --json
python berger.py audit ../broken-roster.csv data/final.csv --json
```

Nine tests passed. The intact sample returned final standings headed by seed 1 on 3; seeds 3 and 4 shared second on 2.5. Its round-one score list was seed 2 on 1, seeds 3/4 on 0.5, seeds 1/5 on 0. The misprint sample returned 1, including wrong colors on line 3 and invalid result on line 4.

I independently replaced the round 1 game 2–5 and round 5 game 4–2 with `*`, then reversed the data rows while retaining the header. The final-results gate returned 1, provisional standings, and two source-specific pending findings: physical line 3, round 5, White 4/Black 2; physical line 15, round 1, White 2/Black 5. Round one counted a single pending game, seeds 3 and 4 sharing first with 0.5; round five counted both pending, with points 3, 2.5, 1.5, 0.5, 0.5 for seeds 1, 3, 4, 2, 5 respectively. This independently checks that the later round did not affect the early standings. An unterminated name starting on line 2 of a 3-line roster yielded structured input_error, physical line 3 and exit code 2.

Verdict: targeted pending diagnostics and timeline pass at this exact commit. The tests cover local scoring and audit, without assessing official certification.
