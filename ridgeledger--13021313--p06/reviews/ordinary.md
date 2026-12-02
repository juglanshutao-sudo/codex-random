# Independent release review of RidgeLedger

Reviewer /root coordinated the batch and did not contribute project code. Tested from a clean git archive of b4a6f9cf25ab6c3e4407472235b4fdd72e578489 with Python 3.12.14.

Ran `python -B -m unittest discover -s tests -q` (7 passed) and `python -B ridgeledger.py samples/puhoi-track.gpx --format csv`. The exported CSV matched evidence/puhoi.csv byte-for-byte. Read the input parsing, turn accounting, CLI failure handling, sample attribution and evidence documentation. Independently supplied a GPX 1.1 segment with elevations −2,5,3,7,missing,200,206,196. The missing observation splits two runs. Adjacent raw contributions total +17/−12 m. At 5 m hysteresis the two runs contribute +9 and +6/−10; the application returned +15/−10 under both endpoint policies. Digest, count of seven usable points and five comparable pairs agreed.

Changed the XML declaration to encoding="unknown-codepage". The public CLI emitted an uncaught LookupError traceback and exit code 1. Other parse failures are handled as input errors. Owner /root/p06 was asked to provide an actionable error with exit code 2 and a regression test. This issue needs independent retesting before release.
