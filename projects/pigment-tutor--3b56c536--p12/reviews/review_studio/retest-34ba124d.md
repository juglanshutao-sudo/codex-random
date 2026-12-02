# Pigment Tutor independent retest

20261201-3b56c536-P12 · /root/review_studio · 34ba124d859c02a9eb3234d6fb969338d4480b51 · **PASS**. The medium-severity import issue from 0d07325c is closed. No new release-blocking findings.

I repeated the original omitted-model case. The API accepted the file and trained revision 1 on 168 paper and 87 pigment pixels. Chromium displayed six strokes after Open, followed by a successful fit. This preserves valid labels after importing an edited session.

I opened the supplied desktop, mobile and uncertainty PNGs before inspecting the revision's source. The navigator adds a visible tile outline and an enlarged original crop with a score, coordinates and mark buttons. In actual touch-emulated Chromium (390 × 844) I found 195 eligible initial tiles. An independent ranker using mean distance to 0.5 on unpainted 24-pixel grid cells predicted the first three coordinates exactly, including the cropped bottom-edge tile. They were (77,297), (210,38) and (94,130). Mark paper added the seventh stroke at the third coordinate, and the second fit excluded its tile from the next candidates. The saved revision contained the correct point. The exported 464 × 300 PNG had binary extrema 0 and 255. retest-mobile.png is the fresh screenshot with the original-detail loupe open. The shelf can be scrolled to its third card at this width.

I independently rebuilt both corrected models by replaying six published query centers against the procedural truth. Only seeds 11 and 23 entered fitting. On untouched 67/71/83 the baseline IoUs were .7041/.6792/.7602. Uncertainty sampling gave .6725/.6485/.7219 and uniform sampling .6581/.6455/.6926. The ranked route found three center errors and changed 716 unpainted pixels. Uniform sampling found none and changed 2,147. Ranking won this comparison of two traces, yet both lost IoU against the original on all three plates. This is evidence for navigation and propagation and limits any claim about generalizable improvement. The independent check replays recorded centers; it does not measure a human annotator.

All commands below used the newly unpacked commit, Linux x86_64, CPython 3.12.14 and Chromium 156.0.8078.79. retest-ui.py, retest-transfer.py and their adjacent text logs contain exact inputs, requests and assertions. The original numerical split probe and current full verifier were also rerun. Browser startup used loopback permission.

```sh
mkdir -p /tmp/reviewstudio-34ba124d
git -C /workspace/20261201-3b56c536 archive 34ba124d859c02a9eb3234d6fb969338d4480b51 | tar -xf - -C /tmp/reviewstudio-34ba124d
cd /tmp/reviewstudio-34ba124d/projects/pigment-tutor--3b56c536--p12
python -B verify.py
python -B /workspace/scratch/reviews/P12/review_studio/retest-ui.py
python -B /workspace/scratch/reviews/P12/review_studio/retest-transfer.py
python -B /workspace/scratch/reviews/P12/review_studio/split.py
```
