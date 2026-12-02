# Batch Balance independent review

Project ID 20261201-3b56c536-P08. Reviewer /root/review_tools. Reviewed commit c401be8469c6d1bda576b4f506f06c854ce4ec1b from a Git archive. Linux x86_64 6.18.64, CPython 3.12.14, 2026-12-01.

**Verdict: changes required. Open medium severity finding.**

Distinct stable posting IDs can collapse in the exported witness CSV. Two $25 statement lines and two $25 postings with IDs -01 and '-01 have two possible full assignments. Each line of witnesses.csv shows the literal ID '-01. The displayed witnesses conceal which posting moved. review.json retains the distinct identity and the solver's ambiguity classification is correct. The protective prefix in cell() needs an injective representation including existing leading apostrophes. Check the bank, posting and account text fields.

In 35 independent fixed-seed trials, a separate Cartesian-product oracle enumerated every feasible disjoint allocation for three signed statement lines and five signed postings, group size at most two. It matched every score and classification and verified every emitted primary and alternative witness. A one-combination cap returned incomplete, 1..2, exit 3. Duplicate ledger IDs exited 2 without a partial directory. The pinned sample links bank lines to exact sets and preserves residuals. Exact search cost still depends on configured bounds. The test validates mathematical feasibility, without establishing accounting provenance.

GnuCash documents importing and manually reviewing candidates, Dynamics 365 records the first-match behavior and a setting for manual resolution, and Adyen shows a real bank-statement workflow and signed fee calculations. These support the operational setting. Group feasibility alone cannot establish the origin of a payment. [GnuCash](https://www.gnucash.org/docs/v5/C/gnucash-manual/trans-import.html) · [Microsoft](https://learn.microsoft.com/en-us/dynamics365/finance/cash-bank-management/set-up-bank-reconciliation-matching-rules) · [Adyen](https://docs.adyen.com/reporting/settlement-reconciliation/batch-level/)

## Reproduction

From a freshly extracted archive, the project-relative commands below run the sample, the project's own checks and independent review cases. The Python probe prints its subprocess invocations and results. Independent results, maintainer test log and sample stdout are in this directory.

```sh
git -C /workspace/20261201-3b56c536 archive c401be8469c6d1bda576b4f506f06c854ce4ec1b projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/review-tools-C401
cd /tmp/review-tools-C401/projects/*--p08
python -B verify.py
python -B batch_balance.py sample/bank.csv sample/ledger.csv --locks sample/lock.csv --out /tmp/review-tools-C401/p08sample
python -B /workspace/scratch/reviews/P08/review_tools/probe.py
```
