# Development evidence

| Stage | Goal and changes | Evidence | Remaining |
| --- | --- | --- | --- |
| V0 | Implement the segmented Debian version comparator, check high-risk tilde, epoch, numeric and equivalent spelling cases. | Seven comparison results verified by dpkg in evidence/core.json. | Determine selection at pin boundaries against APT. |
| V1 | Deliver deb822 ingestion, compressed inputs, per-architecture selection, rejection reasons, stable JSON, release gate and original example archives. Implement a temporary APT oracle and version differential tests. | ./verify.sh passed. APT 3.0.3 retained installed at 999, downgraded at 1000 and 1001. 350 comparisons agreed with dpkg 1.22.22; 1441 installed identities retained with no archives. See evidence/verification.json and evidence/sample.json. | Independent review and further reliability work pending. |
