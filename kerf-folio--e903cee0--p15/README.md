# Kerf Folio

Cut one numbered comb, try the edge of the sheet in each opening and keep the fit that worked. Kerf Folio transfers that fit to a mating pair of new cut pieces. The portable JSON record links the stock, machine, source measurements and observations to the engraved lot number.

![Rendered seven-slot comb. Red marks the cut centerline. Blue marks the engraved slot IDs, path widths and 20 mm scale.](evidence/comb.png)

### Try the example

Python 3.10+ with its standard library. Run these commands in this directory. The checked-in example uses illustrative measurements.

```sh
python folio.py show examples/demo/birch.json
python folio.py check examples/demo/birch.json examples/demo/comb.svg
python folio.py pair examples/demo/birch.json /tmp/folio-pair.svg --width 10
python folio.py check examples/demo/birch.json /tmp/folio-pair.svg
```

The sample stock measures 3.00 mm. Slot 04 has a 2.84 mm centerline width. Its logged 3.00 mm opening implies a 0.16 mm full kerf and zero clearance against the sheet. For a 10 mm finished tab, the export uses a 10.16 mm tab path and a 9.84 mm slot path. [Pair SVG](examples/demo/pair.svg) · [Comb SVG](examples/demo/comb.svg) · [Record](examples/demo/birch.json)

### Use a workshop record

1. Measure the stock thickness. Identify the sheet and machine setup in the material, machine and source fields. Enter the **full width removed by the beam** for `--kerf`. Use the same unit for every dimension throughout the record. The exported SVG and engraved widths always use millimetres.
2. Generate the comb. `--count` sets the odd number of slots, from 3 to 21. `--step` controls the difference between adjacent path widths. Slot numbers increase from left to right.
3. In the cutter software, map the blue ENGRAVE group to marking and the red CUT group to a single centerline cut. Select zero additional path offset. Inspect the operation preview at 100% scale and compare the marked gauge against 20 mm. Use the material and cutting settings established for the machine.
4. Try the uncut edge of this sheet in the slots. Log each fit with its slot number. Supply `--opening` if a caliper or gauge measured the opening across its parallel faces. Separate observations may document repeat trials. Pick an **observation number** to save that fit.
5. Export the matching parts. `--width` sets the desired finished cut-tab width, defaulting to stock thickness. Rotate one piece to bring the tongue into the receiving notch.

```sh
python folio.py new trial.json --unit mm --stock 3 --kerf .16 --step .04 \
  --machine "Bed 2 / lens A" --material "Birch / batch 17" --source "Thickness caliper A, full kerf from prior coupon"
python folio.py coupon trial.json trial.svg
# Substitute your observed slot, fit rating and measurement.
python folio.py log trial.json 4 snug --opening 3.00 --source "Caliper A, near entry face"
python folio.py select trial.json 1
python folio.py pair trial.json joint.svg --width 10
python folio.py check trial.json joint.svg
```

Fit ratings are blocked, tight, snug, slip and loose. A blocked observation remains in the log. Choose a fit that admits the stock for a production pair. `--unit in` converts each input dimension by 25.4. Saved field names ending in `_mm` give absolute millimetres. Re-selecting another observation changes the saved compensation and the pair used for future exports. The original comb can still be checked. A busy record reports its sibling lock filename. After an interrupted process, verify that the writer has exited before clearing that lock. Record changes and sheet exports use atomic replacement.

### Transfer a fit using repeated caliper readings

A fit test and a kerf measurement can come from different slots on the same sheet. Select the observation whose **feel** you want. Pass the IDs of dimensional observations from that same run to `--kerf-from`. The program subtracts each slot's own path width from its measured opening, saves every contributing ID and uses their median full kerf. The record retains each original opening and its source.

```sh
cp examples/repeated/trial.json /tmp/kerf-readings.json
python folio.py select /tmp/kerf-readings.json 1 --kerf-from 2 3 4
python folio.py pair /tmp/kerf-readings.json /tmp/kerf-transfer.svg --width 10
python folio.py check /tmp/kerf-readings.json /tmp/kerf-transfer.svg
```

The illustrative readings imply 0.14, 0.16 and 0.20 mm full kerf. The chosen stock fit has a 2.80 mm slot path. At the median this gives −0.04 mm clearance against a 3.00 mm sheet. On a pair with a 10 mm finished tab the same nominal fit has a 9.80 mm slot path and 10.16 mm tab path. Varying the beam across the recorded range gives **−0.08 to +0.04 mm pair clearance**. The upper endpoint permits a gap. The checker reports the range for the uncut stock, the individual finished pieces and the pair. Geometry checks use the widest contributing beam. These ranges describe the supplied trials under the symmetric-cut model. Their endpoints are not statistical guarantees for the next cut. [Measurement record](examples/repeated/trial.json) · [Transfer sheet](examples/repeated/pair.svg) · [Computed range](evidence/v3-range.json)

### Read the geometry

Let T be stock thickness, k full kerf and s slot path width. An ideal slot opens to s+k, while a cut tab of path width t finishes at t−k. Each face moves by k/2. The selected observation gives an effective finished clearance c=s+k−T. A new tab of nominal finished width W gets path width W+k. Its mating slot gets W+c−k. A negative c calls for interference. A qualitative fit carries the initial k estimate forward. Only a separate dimensional observation can refine k. Caliper accuracy, taper and material compression affect that inference.

`check` validates Folio's original SVG against the record, checks the 1:1 page scale, reads the physical widths from the closed contour coordinates, measures the webs and checks the predicted mating clearance. It measures the remaining material after the widest modeled cut, the clearance between the actual engraved vector strokes and the cut band, and the distance from the beam to the page edge. The pair check also measures the space between cut bands. A much larger revised beam can invalidate an earlier coupon. Start a fresh record with the refined kerf when that occurs. SVGs transformed or resaved by another editor can require a new export. The blue engraving consists of paths, including every character, so a machine needs no matching font. The 20 mm gauge is an **engraved span**, independent of beam loss at a cut edge.

![Mating test pieces rendered from their manufacturing SVG.](evidence/pair.png)

### Verification and limits

The record accepts sheet thicknesses of 0.2–30 mm, slot centerlines of 0.1–40 mm, increments from 0.001 mm and finished tab widths of 0.2–100 mm. The program rejects combinations leaving inadequate geometry. The coupons test parallel faces on one axis. Changes in grain, focus, stock lot, orientation, finish, and flex change a real fit. Keep the tool settings and material attached to the record. No machine was connected for development. The examples demonstrate dimensions, operation layers and saved observations. Assembly force, strength, physical scale on a particular controller and repeatability need a shop cut.

```sh
python probe.py
python tools/envelope.py
python -m unittest discover -s tests -v
sh examples/regenerate.sh /tmp/kerf-folio-new-demo
inkscape examples/demo/comb.svg --export-filename=/tmp/kerf-folio-proof.pdf
pdfinfo -box /tmp/kerf-folio-proof.pdf
```

[Development and verification](docs/iterations.md) · [Workshop demand and three references](docs/references.md) · [Full example run](evidence/demo-run.txt)

Project 20261201-e903cee0-P15. Owner /root/p15. All generator code, vector glyphs and example artwork were authored for the project. The linked fabrication reports and manuals remain with their authors.
