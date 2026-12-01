# Development record

| Stage | Goal and change | Actual validation | Remaining |
|---|---|---|---|
| V0 | Establish the signed change of origin before touching FITS. Added a direct integer algebra probe against the original detector map. | python3 probe.py, 625 ordered rectangles and 4,225 exact point comparisons in evidence/basis.json. | Prove serialization and byte order in real files. |
| V1 | Implement scan, crop, atomic publication and re-open coordinate check. Added an original multi-HDU sample, receipts, passed and rejected examples, public CLI instructions. | ./verify.sh passed on Linux with 72 crop cases, both matrix encodings, six BITPIX depths, full frame/single pixel, four directions, and failures. Example output and SHA-256 of its pixel payload in evidence/reverse.json. | Independent review pending. Broaden evidence using a second FITS reader. |
