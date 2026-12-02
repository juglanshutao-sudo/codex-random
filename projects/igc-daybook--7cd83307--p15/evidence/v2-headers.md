# V2 header regressions

V1 frozen at 0ac4363e. New assertions failed for both independently submitted counterexamples. V2 implementation SHA-256 9d722bbfd57153e80176e2f25bd53c9c23d00d1c233fb276152f0adc0b47034b, test file SHA-256 16421411fc852c465dac382f412ab0ea55ffaa5b5366c84a1cb0b2b281ffd10d.

| Source case | V1 observed | V2 CLI outcome |
|---|---|---|
| Second I declaration after first B | Conflicting interpretation implies .1 to .9 over 0.8 s | Exit 2, line 4: late I record follows a B record |
| Two different pending date headers | Start date Jan 1, only fix Jan 2 | Exit 2, line 2: conflicting pending date header from line 1 |
| Repeated matching dates, then explicit day change after a fix | Supported inputs | Fixed test returned Jan 1 23:59:59 and Jan 2 00:00:01 |

Checked `python3 -B -m unittest discover -s tests` (12 pass) and pinned public-flight comparison (all 7 aggregates still equal). At this stage the altitude check still compared the level of each pair; rapid changes common to both channels could pass the difference threshold.
