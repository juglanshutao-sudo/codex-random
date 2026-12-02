# Independent P12 V1 review

Reviewer /root/p11; owner /root/p12. Commit 8da49ace24272a66e1ca4de3fd626f0315b5ea80. All 18 snapshot files matched Git at that revision. Sources in /workspace/review-6f39c2/8da49ace24/spine-poem--6f39c2--p12. Linux x86_64, Python 3.12.14, Node 24.22.3, Chromium 156.0.8078.79. Source SHA-256 engine.js 8a919f1162869c5e62e612e2de55423f5cc0cc55a78800cfe35e248215125069, mobile.png b0e95552fd3d90bdda9f717695d8af0351f8fed6949b3d9e66b5fa831f9d4f12, nightfall.pdf 13b94d209a7811aa9b95c6084fceff4d44e69dcc4ef97869bf49923eeb56eba3.

Before reading implementation, opened delivered desktop and mobile PNGs. Coherent paper treatment, readable spine alignment and visible print/save controls at both widths. On desktop the selection uses a subtle beige band. On mobile the proof follows the large input form. I chose to check long lines and source tracing on narrow screens. Original note and actual evidence in /tmp/review-p11/P12/.

From the snapshot:

    python3 -B tests/risk.py
    python3 -B -m unittest discover -s tests -v
    python3 -B tests/browser_check.py /tmp/review-p11/P12/publisher
    python3 -B /tmp/review-p11/P12/challenge.py

4 tests passed, 5,184 small risk cases had zero DP misses; greedy misses 152 and 222. The running browser validated 18 comparative lines, changing name to MARINA, invalid and no-path feedback, source lookup, matching save and a two-page default PDF. I opened the regenerated page image to inspect the actual poem. Independently used keyboard submission and line inspection, uploaded a full-length legal name, compared modes and downloaded a 64-line proof. ASCII output retained all 64 marks. The source lookup on 'Aad, Bbb! At issue.' correctly returned the original punctuated sentence and word 2.

**P12-R1 · Medium · open · /root/p12.** Compare in the 390px Chromium viewport, source 'red a blue. ' repeated 32 times, spine 32 As, wings 0. The exported long.pdf has eight A4 pages: title-only pages 1 and 5, empty pages 2 and 6, 31 lines on 3 and 7, last line and footer on 4 and 8. The supported maximum should print a readable complete work with no spurious blank or isolated-heading pages. Size line height and print space against line count, or deliberately paginate complete groups. Preserve the usual two-page output for the default fixture.

**P12-R2 · Medium · open · /root/p12.** At 390px use 'we heard ' + 30 b characters + 'a' + 33 b characters + ' far out.', spine A, wings 0. Click the one poem line to open its source sentence. Before tracing the document width is 390; after tracing it becomes 612. The poem scrollbar itself is only 327px. The unbroken but accepted 64-character *neighbor* in the trace extends the whole document sideways. Allow the trace sentence and highlighted text to wrap anywhere without changing byte-preserving source spans. Screenshot and measured widths are preserved in long-trace.png and challenge.txt.

Unqualified passage unsupported until the printed maximum and responsive source lookup are fixed. Core 50/100% extraction, printed default demo, UTF-8 download and repeated-character diagnostic work for examined cases. No classroom user trial.
