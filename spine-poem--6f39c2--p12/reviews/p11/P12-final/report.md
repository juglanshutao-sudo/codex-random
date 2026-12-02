# P12 final independent review

Reviewer /root/p11. Owner /root/p12. Final SHA 06190ce3536c2a43d1fc5620860ae9fb4413357d, exact snapshot /workspace/review-6f39c2/06190ce353/spine-poem--6f39c2--p12, all 21 files compared byte-for-byte with Git. Linux x86_64, CPython 3.12.14, Node 24.22.3, Chromium 156.0.8078.79. Final engine SHA-256 6d19ab507f2cd8e587a18e427d4e4fd0db5d24f5ccc38f9e4bebb64c7f984320, distributed PDF 7d87c11c5024eea804e062caaf2ee740c582d85e6c75a51c45625cf0507e688c.

Opened newly submitted desktop/mobile PNGs before reading the final code. New Earlier/Later choices and the source occurrence count appear beside the selected passage. On the desktop screenshot the first line moved to 'a bell leaNs'; the mobile keeps the initial reading. The proof and the source fragment remain visually distinct. Then reviewed the committed CSS, print sizing, anchor-aware engine and UI changes.

    python3 -B -m unittest discover -s tests -v
    python3 -B tests/risk.py
    python3 -B /tmp/review-p11/P12-final/challenge.py
    python3 -B tests/browser_check.py /tmp/review-p11/P12-final/browser

Six test cases passed. The 5,184 bounded base examples had zero DP mismatches. The final suite additionally compares legal anchors against a small brute-force oracle. In the real browser the first-line source choices visited words 3→12→3 and the alternate download matched the CLI. An additional independent CLI run on 'a bb c. a b c.', spine ABC, 100%, zero wings, produced status 0 and source words 1,5,6 with pin 2:5:1, status 1 with the letter-correct but unreachable 2:2:2, and status 2 with mismatched 2:6:1. Exact UTF-8 source/word identity survived these choices.

**P12-R1 closed.** Re-ran the original max-name challenge, A×32 and source 'red a blue. '×32, Compare, 390px. Real long.pdf now has exactly 2 A4 pages, each containing all 32 marked lines; independent text extraction counted [32,32]. Default proof still has two pages. I viewed the regenerated long-print.png and saw the header, entire vertical poem and footer on one continuous page.

**P12-R2 closed.** Re-ran the identical legal 64-character-neighbor challenge. Before and after keyboard source inspection, document width remained 390 (previously 612). The actual rendered long-trace.png shows the complete phrase wrapping within the trace panel, with the source highlight and occurrence controls intact. Full commands, outputs, PDFs and screenshots are in /tmp/review-p11/P12-final/.

Verdict: passage supported for the stated English constraint-writing and proof workflow. No open V1 issue. Fixed-width Unicode glyph appearance and abbreviations' sentence boundaries remain subject to the documented limitations. The trials validate the extraction and layout; literary merit and physical-reader evaluation were outside the tests.
