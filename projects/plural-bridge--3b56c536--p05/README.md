# Plural Bridge

A changed gettext plural selector can leave every translation slot populated while serving the wrong word for some counts. Plural Bridge creates a candidate UTF-8 PO, a plain-text release worksheet and a full JSON record for the release engineer and translator reviewing that change. For each new slot, the worksheet shows every reachable old slot, its text, and the smallest count that selects the pair.

## Run a migration

From this directory, with Python 3.12 (tested on 3.12.14), run the following with a fresh output directory name. The migration uses the Python standard library and works offline.

```sh
python bridge.py samples/source.po --rule 'nplurals=2; plural=(n % 10 == 1 ? 0 : 1);' --out proposal
python -B verify.py
```

Open `proposal/triage.txt` alongside `proposal/candidate.po`. The worksheet lists unresolved slots first, followed by copied slots whose split warrants linguistic review. `proposal/review.json` contains the complete relation and source text. Exit 0 means the proof and export succeeded. The summary reports how many entries need fuzzy review. Exit 2 prints a diagnostic for unsupported rules, invalid input or file errors. The output's parent directory must exist. Each run stages all three files and publishes the completed directory. Existing output paths are refused.

### What the worksheet tells the translator

In the supplied cart context, new slot 0 gets old slot 0 at count 1 (`%d parcel`) and old slot 1 at count 11 (`%d parcels`). Pick a translation after checking both counts. The identical pair of source strings in the manifest context can carry over. The context remains part of the message identity.

| Slot status | What is in the candidate |
| --- | --- |
| copied | Exactly the one nonempty value shared by all reachable, non-fuzzy old candidates |
| conflict | Empty slot. Each competing text and count appears in the worksheet |
| source_fuzzy | Empty slot. The original entry's translations need review |
| source_incomplete | Empty slot. At least one contributing old slot is empty or missing |
| unreachable | Empty slot. The proposed expression never selects this index |

A slot with `split_review: true` receives text from an old class that has split across multiple new indices. A copied value preserves the old string, while the new grammatical distinction can still require editing. Review those rows even when the candidate is non-fuzzy. One unresolved slot marks the whole entry fuzzy, so gettext compilers normally omit it until a translator resolves all slots and clears the flag. The `source_slots` map retains supplied text, including unreachable old slots. JSON null in a candidate row means a missing old slot. An empty string means an explicitly empty translation.

[Original catalog](samples/source.po) · [Changed-rule example](samples/changed/review.json) · [Slot permutation](samples/permuted/candidate.po)

## Three-form release rehearsal

The original synthetic Polish fixture uses the last digit to choose its “few” form. The proposed selector adds the teen exception. Both entries pass a non-fuzzy, nonempty-three-slot completeness check. Compiling an unchanged-slot catalog with the new header changes the file label at 12, 13, 14, 112, 113 and 114 within the tested range 0–199. The abbreviated unit remains identical at all 200 counts. The certified worksheet covers all nonnegative counts, flags the file-label conflict at new slot 2 with witnesses 0 and 12, and identifies three copied slots for split review. This tests two artificial messages and makes no claim about the incidence of upgrade bugs in Polish catalogs.

```sh
python bridge.py samples/polish.po --rule "$(cat samples/polish-new.txt)" --out release-pl
python -B evidence/polish_baseline.py
```

[Release worksheet](samples/polish-upgrade/triage.txt) · [Full relation](samples/polish-upgrade/review.json) · [Compiled lookup baseline](evidence/polish-baseline.txt)

## Why a finite scan proves the relation

Use nonnegative integer counts. Constants and comparisons of raw `n` against a literal `k` are constant after `k`. Each `n % d` repeats every positive `d` counts. Set the tail start to one plus the greatest raw threshold across both selectors, or zero when neither has one. Use the least common multiple of all modular divisors, or one when none occur. Boolean operations, comparisons and conditional selection preserve the resulting tail period by composition. Every later count therefore has the same old and new indices as a count in the first full period after the prefix. Scanning the prefix and that period in ascending order also gives the least witness for each edge. The worksheet records the start, period, count of enumerated values and reachable edges.

Literal syntax is canonical unsigned decimal. Supported operators are parentheses, comparisons, prefix `!`, `&&`, `||`, and right-associative `?:`, with C precedence. A raw count needs a comparison with a literal (either side), or the form `n % positive_literal`. Modulo results may themselves select a slot. Expressions have a 1,000-character and 220-token limit, literals a 12-digit limit, slot counts a 32-slot limit, and a proof covers at most 100,000 explicitly evaluated counts. Out-of-range reachable indices, arithmetic outside the subset, and over-budget certificates are diagnostics. An enumerator that stops at count 999 misses the supplied probe's change at 10001.

UTF-8 PO support includes context, comments, flags, previous-message comments, multiline fields, empty and missing slots, standard named C escapes, homogeneous LF/CRLF, and obsolete comments. The reader requires an active, non-fuzzy header first with one UTF-8 Content-Type and one Plural-Forms declaration. It rejects unsupported active directives, numeric escapes, duplicate active keys and malformed active field layouts. The editor replaces header string lines and active plural translations, adding fuzzy where required. Singular data and obsolete text pass through. Translated text and format placeholders are carried as exact strings. The certificate covers selection and string equality. Grammar, placeholder correctness, and safety of deploying a fuzzy catalog require their normal translation checks.

## Evidence and comparison

* Django ticket 30439 records a real upgrade in which different Czech formulas and slot counts interacted. This motivates migration review and gives no incidence estimate. The sample is a small original fixture, independent of that incident. [Ticket](https://code.djangoproject.com/ticket/30439)
* GNU gettext defines executable plural selectors and documents modular examples. The project proves the documented subset above. The upstream manual page returned HTTP 503 in the implementation session. The design also cross-checks selectors against Python's gettext implementation. [Manual](https://www.gnu.org/software/gettext/manual/html_node/Plural-forms.html)
* Babel exposes the number of plural forms and a locale's plural expression. A locale default alone cannot compare two explicit application formulas. Our tests reopen the result with polib, compile it to MO and exercise context-aware GNUTranslations lookups. [Babel catalog API](https://babel.pocoo.org/en/stable/api/messages/catalog.html)
* Weblate documents checks for incomplete plural translations. Both old slots in the cart fixture are filled, yet a changed selector merges unequal strings. Our worksheet identifies the conflicting pair and its counts. [Checks](https://docs.weblate.org/en/latest/user/checks.html)

## Reproduce the evidence

`python evidence/v0_probe.py` reproduces the three baseline probes. `python -B verify.py` regenerates the example candidates, compares the published outputs, reopens them with polib 1.2.0, compiles MO data and compares live gettext lookups. Further tests cover invalid declarations, proof cap exhaustion, missing and fuzzy source text, split flags, preserved metadata and failed output transactions. See [iteration history](ITERATIONS.md) and [test transcript](evidence/v3-tests.txt).

Original code, fixtures and text are under the [MIT license](LICENSE). The verification-only [polib](https://pypi.org/project/polib/1.2.0/) dependency is shipped unmodified from its 1.2.0 wheel with its [MIT notice](vendor/polib-LICENSE.txt). Linked reference materials belong to their publishers.
