# Plural Bridge independent review

Project ID 20261201-3b56c536-P05. Reviewer /root/review_tools. Reviewed commit c401be8469c6d1bda576b4f506f06c854ce4ec1b from a Git archive. Linux x86_64 6.18.64, CPython 3.12.14, 2026-12-01.

**Verdict: changes required. Open medium severity finding.**

A fuzzy flag separated from its message by an empty line is silently discarded during classification. The project announces “0 fuzzy” and both slots copied. polib reads both original and exported entries as fuzzy. Compiling the export to MO and loading it through Python GNUTranslations returns the source-language words. A release engineer following the worksheet could skip the exact entry requiring review. Keep pending flags across blank lines until the entry they describe or reject this layout with a diagnostic. Recheck blank-separated fuzzy headers as well.

The fresh fixture changes a contextual French message from n!=1 to n==1. Its compiled before/after lookups agree at 0, 1, 3, 88,001 and 100,000,000. A second rule creates a conflict precisely at n=88,001. The finite prefix and period capture it and the exported entry carries fuzzy. Variable multiplication exits 2 and leaves no partial directory. Source inspection supports the periodic tail argument for its restricted grammar. Independent executable probes exercise string selection and file semantics only.

The concrete upgrade incident includes real-world variation in slot order. The GNU manual supplies numeric expression semantics. Babel records contexts, plurals and flags in its catalog API. These references support the workflow and interpretation, without supplying performance or prevalence estimates. Direct Django/GNU fetches hit 429/timeout, so their primary-site indexed pages were checked as well. [Django #30439](https://code.djangoproject.com/ticket/30439) · [GNU gettext](https://www.gnu.org/software/gettext/manual/html_node/Plural-forms.html) · [Babel](https://babel.pocoo.org/en/stable/api/messages/catalog.html)

## Reproduction

From a freshly extracted archive, the project-relative commands below run the sample, the project's own checks and independent review cases. The Python probe prints its subprocess invocations and results. Independent results, maintainer test log and sample stdout are in this directory.

```sh
git -C /workspace/20261201-3b56c536 archive c401be8469c6d1bda576b4f506f06c854ce4ec1b projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/review-tools-C401
cd /tmp/review-tools-C401/projects/*--p05
python -B verify.py
python -B bridge.py samples/source.po --rule 'nplurals=2; plural=(n % 10 == 1 ? 0 : 1);' --out /tmp/review-tools-C401/p05sample
python -B /workspace/scratch/reviews/P05/review_tools/probe.py
```
