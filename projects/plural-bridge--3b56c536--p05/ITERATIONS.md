# Iterations

## V0 — Can a late exception or class merge escape sample testing?

Compared two standard-library gettext selectors over a manually derived prefix and one full period. The swap had two edges. The modulo rule produced three edges with a conflict at counts 1 and 11. Counts 0 through 999 missed the late exception at 10001. This established witness enumeration on three hand-checked inputs. It still depended on hand-picked bounds. [Probe](evidence/v0_probe.py) · [Raw results](evidence/v0.txt)

## V1 — Migrate an actual catalog with a derived bound

Added the restricted parser, compositional bound, exact relation, entry decisions, field-span editor and staged CLI export. Two sample proposals exercise a pure permutation and a disagreement. A second PO reader and compiled GNUTranslations lookup verify the actual outputs, including contexts and translation selection. The migration preserves the complete old text of fuzzy and conflicting entries in the worksheet. The candidate remains subject to linguistic review for splits. The JSON worksheet currently requires manual filtering during release triage. [Verification](evidence/v1-tests.txt)

## V2 — Align worksheet flags with compiled catalog behavior

The independent reviewer found a fuzzy flag followed by a blank line. V1 marked both slots copied while the independent reader saw the entry as fuzzy and its compiled MO omitted the entry. Reproduced the exact discrepancy, then retained pending flag lines through blanks and continued clearing them at obsolete records. Added regression tests for current contextual entries, comments, occurrence and previous-id metadata, compiled fallback, and fuzzy headers across blank lines. The reviewer probe now reports two source_fuzzy slots. Ten tests passed. Fuzzy entries still require a translator's review. [Original review](reviews/review_tools/report.md) · [Repair reproduction](evidence/v2-repro.txt) · [V2 checks](evidence/v2-tests.txt)

## V3 — Make split and conflict review usable during release

Added a separate triage.txt to each export. It groups unresolved decisions and copied split classes by the type of translator action, printing context, the source pair, candidate fuzziness, original strings and least witnesses. Fully preserved nonsplit slots are omitted. Added a three-form Polish rehearsal and compiled a header-only baseline with unchanged strings. Among two complete source entries the baseline changed one entry's output for six of the first 200 counts. The proof found one conflict, while the equal unit strings from the second entry remained copyable. One unresolved slot and three copied split slots appear in the queue. Eleven offline tests passed, including three-file regeneration and baseline replay. Linguistic acceptance of split forms still requires a translator. [Triage](samples/polish-upgrade/triage.txt) · [Observed baseline](evidence/polish-baseline.txt) · [V3 checks](evidence/v3-tests.txt)
