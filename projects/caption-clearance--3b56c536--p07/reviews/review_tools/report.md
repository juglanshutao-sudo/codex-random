# Caption Clearance independent review

Project ID 20261201-3b56c536-P07. Reviewer /root/review_tools. Reviewed commit c401be8469c6d1bda576b4f506f06c854ce4ec1b from a Git archive. Linux x86_64 6.18.64, CPython 3.12.14, 2026-12-01.

**Verdict: changes required. Open high severity finding.**

The exported subtitle visibly truncates a valid sentence in the named Chromium profile. With no protected regions the source wraps onto two lines and displays the full instruction ending “releasing the pressure valve.” The exported percentage-positioned cue is marked placed and stops partway through “indicator.” Painted bounds change from [20,318,624,359] to [64,281,576,301]. Both native track objects still contain the full payload. Losing the displayed sentence is a release blocker. The same behavior can clip a wide 39-character line. Test actual displayed text or painted lines, alongside collision measurements. A subsequent reviewer experiment changing only the generated line setting to line:-3 restored both complete visual lines at y=297–338. Such a change also requires recalibrating the predicted boxes. Retaining unverified tracks for review is another option.

In the publication fixture, alternating obstacles route short captions above and below the marks, and the terminal report names both alternatives blocked by the full-frame slide. In a fresh two-cue native run the lower cue avoided a marked red meter, the next cue stayed for review throughout 2–4 s, and inverted rectangle coordinates exited 2 without an output directory. See blind.md for observations recorded before reading brief/source and the two longline PNGs for a native before/after comparison. The completed native run used Chromium 156.0.8078.79 at 640×360, device scale 1, Playwright 1.62.0 and an FFmpeg-generated local video. Browsers on other platforms were not tested.

DCMP's editorial guidance and the FCC proceeding document the placement problem. The cited W3C draft describes position, line, cue width and wrapping. The published PDF returned 403 when directly retrieved in this review; the technical conclusion rests on the native test and accessible draft. The references do not validate editorial savings or legal compliance. [DCMP](https://dcmp.org/learn/597-captioning-key---text) · [FCC 14-12](https://docs.fcc.gov/public/attachments/fcc-14-12a1.pdf) · [WebVTT draft](https://www.w3.org/TR/2026/CRD-webvtt1-20260520/)

## Reproduction

From a freshly extracted archive, the project-relative commands below run the sample, the project's own checks and independent review cases. The Python probe prints its subprocess invocations and results. Independent results, maintainer test log and sample stdout are in this directory.

```sh
git -C /workspace/20261201-3b56c536 archive c401be8469c6d1bda576b4f506f06c854ce4ec1b projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/review-tools-C401
cd /tmp/review-tools-C401/projects/*--p07
python -B tests/check.py
python -B clearance.py examples/studio.vtt examples/studio.json --out /tmp/review-tools-C401/p07studio --fail-on-review
python -B /workspace/scratch/reviews/P07/review_tools/longline.py
python -B /workspace/scratch/reviews/P07/review_tools/probe.py
```
