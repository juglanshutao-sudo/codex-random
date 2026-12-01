# P01 methods and implementation review

Project ID `20261201-3b56c536-P01`. Reviewer `/root/research_methods`. Immutable commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`. First review, 2026-12-01. CPython 3.12.14, Linux 6.18.64 x86_64. Matplotlib 3.10.8 for figure inspection.

**PASS for methods and implementation.** No open finding.

The conditioning-on-head recurrence charges each discordant pair once. Using the least common multiple gives integer group contributions and preserves exact ties. Both rules use the same candidates, ballots and optimizer. The group prototypes and individual jitters have separate repeatable streams. The two dependence regimes have the same marginal perturbation kernel. Equal total group weight necessarily agrees with ballot weighting when the sizes are equal.

I tested 30 additional profiles with two through six non-ASCII candidate names and groups of two, three and five voters. The independent scorer evaluated every candidate permutation by set subtraction on ordered pairs with rational group weights. All 60 fitted objectives, forced-head losses, winner sets, lexical witnesses and top credits agreed. Repeating every ballot of just the three-person group fivefold left the group results identical in all 30 cases. An invalid repeated name returned a diagnostic and exit 2.

Recomputing credit from planted top choices and winner sets for all 480 rows gave exactly 120 distinct seeds per cell. In the imbalanced correlated cell the difference was 11/60, with 41 gains, 19 losses and 60 ties. Its paired standard error was 0.055488. In the imbalanced independent cell the difference was −17/80 (standard error 0.049741). Each equal-size cell had 120 ties between methods. Across-cell seed reuse and the particular swap model limit interpretation. Witness distance is inherently tie-rule dependent, and the primary endpoint correctly gives fractional credit to all possible heads.

The cited ranking systems are methodological context. This review independently checks the strict complete-ballot objective and synthetic comparisons, without claiming parity with a package's incomplete or tied-ballot modes.

## Commands and raw evidence

I used an isolated git archive and read the assigned frozen brief, README, model/CLI code and protocol. No project source was changed. The study output directories are outside the archive's project directories.

```sh
git -C /workspace/20261201-3b56c536 archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 -- projects _lab/batches/20261201-3b56c536/briefs/P0{1,2,3,4}.json | tar -x -C /tmp/research-methods-UpeFfc
cd /tmp/research-methods-UpeFfc/projects/panel-rank-weighting--3b56c536--p01
python3 -B panel.py analyze examples/profile.json > /workspace/scratch/reviews/P01/research_methods/command1.log 2>&1
python3 -B experiment.py /tmp/research-methods-UpeFfc/p01-run > /workspace/scratch/reviews/P01/research_methods/command2.log 2>&1
python3 -B verify.py > /workspace/scratch/reviews/P01/research_methods/command3.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P01/research_methods/independent.md | bash > /workspace/scratch/reviews/P01/research_methods/independent.log 2>&1
```

All top-level commands exited 0, including the independent drivers that asserted intentional invalid-input exit codes. Each redirected file preserves raw stdout and stderr. The independent Markdown files contain executable command bodies and inputs. The author verifier was used as a reproduction check alongside the independent experiments.
