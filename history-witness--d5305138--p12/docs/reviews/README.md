# Independent review status

V1 is implemented and locally verified; independent review is pending.
The author has not issued a passing review for this project.
The batch maintainer will bind an immutable source commit, dispatch reviewers and
return findings for V2. Reviewers should execute the README commands, inspect
`tests/oracle.py`, pending semantics, partition proof, reducer limitations and
`artifacts/*.preview.png`. Raw outputs are evidence, not a substitute for re-running.

Required independent check: attempt a pending-write false negative, compare the
atomic torn-read example with its passing per-key projections, tamper with a witness,
force each budget, and inspect whether reduction's narrow formal contract is clear.
