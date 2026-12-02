# Iteration evidence

## V0 · 2026-12-02

The uncertainty was whether a finite one-based complement, ordered input duplicates and two different group memberships could be checked simultaneously. Created an eight-record synthetic GRO and unsorted NDX including two occurrences of ID 2 in A. An independent Python-set probe checks handwritten union, intersection, complement and gap lists, source order, and the GRO record count. Ran `python3 evidence/probe.py` before implementing the CLI. All four sets matched. The probe handled only the exact fixture grammar and lacked expression parsing, provenance and export. [Probe](evidence/probe.py) · [Raw output](evidence/v0.txt)

## V1 · 2026-12-02

Implemented a validated source reader, byte hashes, interval arithmetic, expression parser, multi-group coverage sweep, JSON traces and exclusive streamed export. Ran the five-command workflow in the README, including the negative partition case through the test suite. Exported IDs 3, 6 and 7, reopened them, verified duplicate source lines and compared the NDX bytes to a literal oracle. A declared domain of 2,147,483,647 returned the complement cardinality without expanding the domain. Ten tests pass, including 600 seeded oracle comparisons against ordinary Python sets. Native `gmx` was absent from PATH. Independent review and follow-up iteration were pending at this checkpoint. [V1 tests](evidence/tests-v1.txt) · [Original groups](evidence/inspect.json) · [Audit](evidence/audit.json) · [Export run](evidence/derive.json)
