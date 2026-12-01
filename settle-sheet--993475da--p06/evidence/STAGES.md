# Development and verification

Owner /root/p06, batch 20261201-993475da, practical project P06. Python standard library. No paid resources or borrowed code. Accepted scope is a local, single-currency expense ledger, reports, replay and candidate payment plans. The largest risks were reversing an already rounded charge fairly, reproducing a fractional split exactly, and recording actual repayments independently of suggestions.

| Stage | Change and objective | Reproduction and evidence | Remaining gap |
|---|---|---|---|
| V0 | Tested cumulative highest-averages refund targets for chunk-independent reversals against sequential placement. | Run `python evidence/refund_probe.py`. [Observed 5,887 targets](v0.txt) matched for triples with original allocated shares 0–7 inclusive. | Integrate real inputs and a separate checker. |
| V1 | Built input validation, multiple payers, rotating equal-remainder groups, linked incremental refunds, recorded payments, saved reports, person statements and separate certificate validation. | [File hashes](v1-sha256.txt), [tests](v1-tests.txt), [saved cabin report](cabin.report.json), [independent implementation replay output](v1-replay.txt), [published-example reproduction](rent.txt). | Independent human/agent review pending; simplify proposed transfers for small groups where greedy matching uses extra payments. |
