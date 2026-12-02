# Pigment Tutor

Paint two kinds of examples on a scanned print, fit a local classifier and inspect the separation on another plate. The proof bench opens with a seventeenth-century Japanese textile design and six labeled strokes. The editable [two-plate session](evidence/corrected-session.json) shows a second fit with additional examples from a different print.

![Brush editor with the museum stencil detail](evidence/desktop.png)

## Open the proof bench

Python 3.12 with NumPy, SciPy and Pillow runs the editor and experiment. Tested with CPython 3.12.14. Install the pinned packages if needed.

```sh
python -m pip install -r requirements.txt
python server.py
```

Open **http://127.0.0.1:8712**. The editor uses local files and loopback requests. Choosing a link to the museum opens its public website. The server accepts an alternate port through `--port`.

1. In **Brush examples**, select **Pigment** or **Paper** and paint on the reproduction. Overlapping strokes take the latest label. The canvas also accepts arrow keys, Shift + arrow for ten pixels and Space to paint.
2. Choose color or color plus texture and select **Fit classifier**. Inspect the overlay, binary mask, continuous score and uncertainty. Moving **Ink threshold** updates the mask immediately. A changed training set shows **edits pending** until the next fit.
3. Select another plate or **Add plate** to apply the fitted model. Use **Bench guide → Start a blank session** to clear the supplied labels and train from scratch on your own material.
4. Save a session JSON to keep the working rasters of uploaded plates, transformed coordinates, stroke order, feature normalization, fitted weights, revision, training provenance and threshold. Reopen it through **Open session**. Save before closing the tab. The bundled plates are referenced by their local IDs.
5. Export a binary mask PNG (white = pigment) or the 16-bit uncalibrated pigment score (pixel value divided by 65,535). Uncertainty is `1 − |2s − 1|` and highlights scores near an even split. Save the JSON alongside these PNGs for provenance.

Uploads permit decoded rasters up to 20 megapixels and files up to 12 MB. EXIF orientation is applied, transparency is composited on white, then Lanczos fits the image into 640 × 640 without enlargement. Input, oriented and working dimensions travel with each upload. All labels and output PNGs use working coordinates. The stored museum detail is an unscaled crop at source bounds [8, 240, 472, 540), in upper-left coordinates. A session holds up to 12 plates and 400 strokes per plate. Local JSON requests are bounded at 32 MB.

## Who might use it

A printmaker tracing a stencil can teach the separation what counts as pigment on their material, inspect uncertain areas and reuse examples across related prints. Some marks are visually indistinguishable from stains even when enlarged. The two classes express a person's editorial choice. A portable classifier and editable masks support iterative proofing. The published annotation and reapplication workflows below motivate the design. Demand for this specific tool has not been measured.

## Model and transfer evidence

The binary logistic learner fits a balanced, regularized likelihood with SciPy L-BFGS. Each class contributes half the total example weight. Only the labeled pixels determine means and standard deviations. RGB supplies three channels. Texture adds local luminance mean and population spread in 3 × 3 and 9 × 9 windows, plus a central-difference edge magnitude. At the edges, evaluation repeats the outermost sample. See the [fixed split and design record](METHODS.md) and [source code](pigment.py).

At threshold 0.50, each cell shows **foreground IoU / thin-line recall**. “After” adds three sparse strokes per class from seed 23. Neither fit sees pixels from the evaluation plates during training.

| Unseen plate | RGB before | RGB after | Texture before | Texture after |
|---|---:|---:|---:|---:|
| Seed 41 | .979 / .992 | .963 / 1.000 | .676 / 1.000 | .592 / 1.000 |
| Seed 47 | .950 / .961 | .963 / .998 | .714 / .990 | .604 / .999 |
| Seed 59, stained | .314 / .559 | .381 / .781 | .433 / .535 | .445 / .861 |

The texture learner lost foreground IoU on seeds 41 and 47. On the dark, stained plate it recovered more thin lines after the extra strokes, with foreground IoU still below .45. The second fit changed 2,910 RGB decisions and 7,483 texture decisions among 55,194 unpainted pixels on the correction plate. Such changes demonstrate propagation and include both improvements and new mistakes. Results cover three seeded synthetic plates. The second plate's strokes were sampled uniformly from class-pure runs independently of predictions. The synthetic experiment does not measure interactive annotation efficiency. [All 36 trials and raw counts](evidence/trials.json)

On the museum crop, the six marks label 168 background pixels and 87 pigment pixels. At threshold .50 the fitted mask selects 34,904 of 139,200 pixels. Several clusters on the right are selected, including broad blobs spanning small gaps between visible leaves. Parts of the crease and adjacent lettering or dark marks also enter the mask. The export gives a visual starting point for a print separation. The museum supplies no reference mask for this task. [Annotation](evidence/museum-annotated.png) · [Mask](evidence/museum-mask.png) · [16-bit score](evidence/museum-score16.png) · [Fitted model](evidence/museum-model.json) · [Crop record](evidence/museum-record.json)

## Reproduce

```sh
python verify.py
python tools/probe.py
python tools/plates.py
OPENBLAS_NUM_THREADS=1 python tools/evaluate.py
```

The first command checks the saved numerical evidence, reloads both models, enumerates neighborhoods independently at borders, checks brush purity, validates malformed inputs and decodes saved PNGs. The last two commands regenerate procedural and museum artifacts. For a browser-driven check, install Playwright 1.62.0 and provide Chromium (tested 156.0.8078.79). Set `CHROMIUM` to its executable if it differs from `/usr/bin/chromium`.

```sh
OPENBLAS_NUM_THREADS=1 python tools/browser_check.py
```

Add `--capture` to refresh the [desktop](evidence/desktop.png) and [mobile](evidence/mobile.png) views. Browser testing starts an ephemeral loopback HTTP server. [Interaction results](evidence/browser.json) · [Iteration log](ITERATIONS.md)

## Prior work and sources

| Reference | Observed capability | What Pigment Tutor implements |
|---|---|---|
| [ilastik pixel classification](https://www.ilastik.org/documentation/pixelclassification/pixelclassification) | Annotated pixels train a random forest using intensity, edge and texture features. The workflow displays uncertainty and applies a classifier to unseen images. | A two-class linear logistic fit, score-margin uncertainty and new-plate application. The synthetic benchmark measures how far sparse corrections propagate. |
| [Trainable Weka Segmentation](https://imagej.net/plugins/tws/) | Prediction overlays, discrete labels, per-class probabilities and reusable classifiers in ImageJ. | Editable overlay and thresholding, 16-bit foreground scores, and a reloadable JSON model with source strokes. |
| [scikit-image trainable segmentation](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_trainable_segmentation.html) | Trains from nonzero sparse labels and predicts unlabeled pixels from multiscale local features. | Rasterizes brush paths, normalizes on labeled samples and tests both fixed feature banks on held-out geometry. |

The three tools serve as method references. The implementation uses original code and procedural motifs. The MIT license covers the code and original procedural assets. The Met marks the reproduced *Textile Design for Stencil* (Japan, 17th century, paint on paper) Public Domain, Rogers Fund, 1920, object 20.98.1. [Object record](https://www.metmuseum.org/art/collection/search/68421) · [Open Access JPEG](https://images.metmuseum.org/CRDImages/as/web-large/DP14480.jpg) · [Cached source metadata](assets/met-68421-metadata.json)

NumPy and SciPy use BSD-3-Clause. Pillow uses the HPND license. The optional browser check uses Apache-2.0 Playwright and system Chromium, with its own third-party notices. No external fonts are required. Interface work followed the Codex Designer native design and wish-toolkit guides, read on 2026-12-01. Playwright drove the verification directly. [Designer source](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native)

## Inspect a doubtful patch

Select **Inspect uncertain patches** to locate a tile on the current plate. A crosshair on an enlarged view of the original raster shows the exact pixel, with its coordinates and pigment score. **Mark pigment** or **Mark paper** deposits a brush mark there at the current radius. **Next uncertain patch** skips to another location. **Fit classifier** applies the new strokes to all plates. The inspector also works with the score, mask, overlay and original views. [Captured inspector](evidence/uncertainty.png)

The navigator examines 24 × 24 tiles, skipping any tile that already contains a labeled pixel. Within each tile the candidate point has the highest class-margin uncertainty. Candidates require peak uncertainty of at least .70. Tiles are ranked by mean uncertainty, and boundary tiles use their actual area. Cycling through the list revisits available unmarked tiles. A model's uncertainty score measures proximity to its decision boundary.

In one controlled six-label trace on seed 23, the navigator found **three incorrect center predictions**. Uniform sampling with seed 37 found zero. The navigator changed 716 decisions outside its brush marks, and uniform sampling changed 2,147. Both fits lost IoU on all three untouched plates relative to the original seed 11 fit. The navigator gave higher IoU than the uniform trace on each plate. These observations come from one correction plate and one random trace. Radius-one brush marks use the center's truth across a small disk, which can cross fine contours.

| Untouched seed | Initial IoU | Uncertainty queries | Uniform queries |
|---|---:|---:|---:|
| 67 | .7041 | .6725 | .6581 |
| 71 | .6792 | .6485 | .6455 |
| 83 | .7602 | .7219 | .6926 |

Run `OPENBLAS_NUM_THREADS=1 python tools/query_trial.py` to regenerate the trace. The standard verifier recomputes it and checks an independent region-selection oracle with a partial edge tile and an already marked neighbor. Saved labels-only sessions can omit the model field or set it to null. Opening and fitting either representation starts a new model at revision one. [Per-click scores, coordinates, thin recall and counts](evidence/query-trial.json)
