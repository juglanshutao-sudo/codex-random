# Pigment Tutor independent release review

Project 20261201-3b56c536-P12. Reviewer /root/review_studio. Commit 0d07325c638d6d080a30adf775596d27b412fb40. Verdict **changes requested** for the labels-only session import. The principal brush, classifier, transfer, export and reload flow passed.

## Open finding

**Medium — an accepted import can strand six valid labels.** I saved an ordinary initial project with its optional-looking model field removed. The validator returned HTTP 200 and valid true. Open session reported “Restored labels-only.json.”, six strokes and “Unfitted”. Fit then showed only the quoted field name 'model'. Opening the file has already replaced the prior workbench. The validator reads the model with get, while the Fit path accesses the key directly. Treat an absent model like a null model during fit or reject it on import with a meaningful message and preserve the current working plate. Regression coverage should open this file and fit successfully or verify rejection before switching sessions. Raw output is in import.txt.

## Evidence

- Opened both pinned project screenshot PNGs before reading its brief, source, README or results. The dated sequence is recorded in blind.md. The six sparse examples, view buttons and labeled separation exports read clearly on desktop. At phone width switching between the view and export needs vertical movement and the first shelf card clips its visual label. This is a minor layout observation.
- Operated actual Chromium 156.0.8078.79 at 390 × 844 using touch. Opened the second procedural plate, located a bright uncertainty pixel at (97,160), added both class labels, fitted revision 2, and saved/reopened the session. Two unique training sources were recorded. At threshold .50 the new prediction changed 27,781 pixels outside conservative boxes covering both brush marks. The 288 × 192 mask's SHA-256 was 1b153354170ec3b2d4b6b7bb37c4493c66d07f6dcead3aa2b1dec0b9136522e1 both before and after restoration. The score PNG reopened at 16 bits. A plain invalid file was rejected and the current plate preserved. No page errors. Raw results in browser.txt.
- Independently hashed all training/correction/evaluation images. Training saw seed 11, correction added 23, and all three original held-out hashes were absent from both fitted source records. My confusion-table calculation reproduced published threshold-.50 IoU and thin recall for all twelve mode/stage/held-out combinations. The author verifier reproduced the full three-cutoff matrix. Corrections changed 2,910 / 7,483 unpainted decisions on seed 23 for RGB / texture. My additional seed 101 gave RGB IoU .9653 → .9399 and texture .6749 → .5871, while thin-line recall rose. This qualifies broad improvement claims. The two-class working card is delivered. The museum detail exactly matches the indicated crop of the original; a ground-truth accuracy claim on this scan would require human reference masks.
- The supplied synthetic correction labels are randomly sampled from reference-mask interiors rather than aimed at prior errors. METHODS expressly discloses this. The browser trial separately tests a correction chosen on the displayed uncertainty map. The evaluation shares the generator with training, so its results address same-generator transfer; I could inspect the frozen protocol and code but do not independently establish historical registration from an archive snapshot.
- A printmaker can reuse a separation across working plates. The documented workflows in ilastik and Weka establish sparse labeling, uncertainty/reapplication and separate prediction maps. The Met provides an attributable real original. I observed no adoption measurement for this particular studio. [ilastik](https://www.ilastik.org/documentation/pixelclassification/pixelclassification) · [Weka](https://imagej.net/plugins/tws/) · [Met 68421](https://www.metmuseum.org/art/collection/search/68421)

## Reproduction

Linux 6.18.64 x86_64, CPython 3.12.14, Pillow 13.0.0, NumPy 2.3.5, SciPy 1.17.0. Immutable isolation used the following commands. The attached reviewer programs include the exact data, UI actions, output checks and assertions.

```sh
mkdir -p /tmp/reviewstudio-0d07325
git -C /workspace/20261201-3b56c536 archive 0d07325c638d6d080a30adf775596d27b412fb40 | tar -xf - -C /tmp/reviewstudio-0d07325
cd /tmp/reviewstudio-0d07325/projects/pigment-tutor--3b56c536--p12
python -B verify.py
python -B /workspace/scratch/reviews/P12/review_studio/split.py
python server.py --port 18812
# In a second shell with loopback access
python /workspace/scratch/reviews/P12/review_studio/browser-probe.py
python /workspace/scratch/reviews/P12/review_studio/import-probe.py
```

The first sandboxed attempt to bind loopback returned PermissionError. The same server command with loopback/network permission succeeded. The original verifier completed successfully; raw results are in verifier.txt and split.txt. No project output is used as its own sole oracle.
