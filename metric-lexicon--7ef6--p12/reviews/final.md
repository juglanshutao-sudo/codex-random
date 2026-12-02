# P12 · Metric Lexicon V3 final review

Independent reviewer `/root/systems_review`. Product `20261201-7ef6eccb27-P12`, release snapshot `da354ed01579e2bb8232731a041492b2af9bb7f3`. I used Node v24.22.3, ICU 78.3 and Unicode 17.0. The independent check is `python3 -B review_probe.py 12` in this report directory.

## Observed evidence

- `bash verify.sh` exited 0 with seven contract tests and three review regressions. It completed 2,960 full and 5,920 limited oracle searches, including 592 exact searches additionally replayed through traced traversal, 179,536 witness replays and 968 tie expansions.
- The studio query still returned both rank-1 `slip` and `slop` with limit 1 and 6/18 visited pivots. A fresh mixed-EOL, BOM-prefixed TSV combined two canonical spellings of café into aliases totaling 9. Two equal-frequency scientist emoji both produced a one-grapheme replacement witness. A direct TSV query and the snapshot via stdin gave byte-identical traced results. A decomposed radius-zero café request returned the same matches and aliases through both lookup strategies.
- A malformed surrogate on the second request produced zero stdout. Count overflow rejected and attempting to overwrite a snapshot preserved its hash. Plain duplicated `radius` and escaped `rad\u0069us` with another `radius` both returned exit 2, a line-2 duplicate diagnostic and zero stdout. A legal query containing brace, colon and quote characters worked.
- On the same 512 one-grapheme Han terms as the V1 review, untraced exact hit and miss each visited 0 tree pivots and reported 512 bypassed pivots. Explicit tracing visited all 512 and returned equal matches. At radius 1, a one-grapheme stranger returned the full 512-way tie under limit 1, and a two-grapheme stranger returned no hits. Both inspected all pivots.

## Verdict

V3 removes BK-tree work in a normal exact lookup while preserving canonical spellings, frequencies, aliases, trace auditing and fuzzy correctness. It closes the prior duplicate-field issue for JSONL batch requests as documented. A manually edited snapshot with duplicate `frequency` fields still selects the last field before model validation. The documented exact path is ready on the tested inputs. Dense fuzzy searches and the explicit trace remain linear in visited pivots on the tested adversarial dictionary.
