# Editions and checks

## V0 — composition and closure probe

Goal: distinguish an active position shuffle from its reverse and bound the size of a physical edition. A five-token oracle moves tokens directly around two overlapping cycles. Reversing the order changes CADBE to DABCE. Moving back through both inverse cycles restores ABCDE. A 39-position stress example closes only after 15,015 complete passes. It established the need to preflight period before printing. The probe did not produce an edition. [Probe](evidence/v0_probe.py) · [Output](evidence/v0.txt)

V0 identity SHA-256 of the standalone probe: `73f6eda9912cb40f11c7f227abf12e08374771d1e4953e37623bbd27e908931c`.

## V1 — Undertow, version 1.0

Added the parser, compiled pass and stage-aware period, paginated vector proofs, editable artwork, CSV rewind and printable inverse key. Eight blocks create sixteen rows over eight passes, and every movement rewinds. Exhaustive five-position canonical notation and inverse checks cover 120 maps. The command tests rebuild both ledger and XML, check the last change, reject a corrupted ledger and preserve an existing output directory. [Five checks](evidence/v1-checks.txt)

The first proof was rasterized in Inkscape at 760 px wide. The outermost channels meet at the tile edges. A paper-coloured halo around each numeral improves its separation from the adjacent engraved channels. The inverse key was separately rasterized and inspected. The numeral uses the renderer’s installed serif font, and a physical printer proof remains untested. [Proof preview](evidence/proof-preview.png)

V1 compiler file hashes (SHA-256):

```
0b7db019d15392450b64a29544d711df2e590766ba517380db806fb0a213eef5  press.py
7f28e717ef9347820efda699365a6200bb6c48bd252f5414bb609d0b443f36d4  score.py
0d5a986eb23e58c915f1bff8db6eb030e4cbbfe64e99c8388143be12486d5f76  artwork.py
```

## V2 — proof width and ledger provenance, version 2.0

Reviewer /root/p05 reproduced a clipped key and an accepted stage/pass forgery on frozen V1 (42b6137). The widest supported text was re-rendered with Chromium. The V1 right edges were 215.11 and 205.12 mm on the proof and 282.84 mm on the key. V2 uses separate fitted key lines and reserves width for fallback glyphs. All revised fields ended at or before x=149.41 mm against the x=195 mm margin. The damaged CSV now exits 2. The verifier reconstructs the first pass, checks its order, each repeated stage map, inverse, complete period and sequential pass numbers. The new optional source comparison also detects a consistent stage rename. Seven tests passed on V2 before V3 work began. A fabrication master was still missing. [V2 source hashes](evidence/v2-sha256.txt) · [Paired measurements](evidence/v2-layout.txt) · [Test results](evidence/v2-checks.txt)

## V3 — relief carving masters, version 3.0

The relief method requires reversing both the face and lettering. V2 exported print-facing patterns. V3 adds paired true-size impressions and mirrored face-up carving templates with crop marks, a 50 mm calibration bar and ink IDs. Block pitch is editable from 12 to 24 mm. Silt exercises the 24 mm end with asymmetric letters.

The exported A4 sheets for both editions were rasterized at 10 pixels/mm. A digital pull horizontally reflects the black-ink mask of a candidate block. In Undertow, copying the forward drawing onto a block gave a mean intersection-over-union with the reference print of 0.22383 across eight blocks. Using the reversed master gave 0.99750. The five larger Silt blocks gave 0.22533 and 0.99601. Antialiasing accounts for small pixel differences. We visually inspected the two carving sheets and the updated Undertow colour proof. Eight test groups pass. The comparison measures digital geometry; physical impressions and actual press scale remain unverified. [Per-block measurements](evidence/relief-comparison.json) · [Release checks](evidence/v3-checks.txt)

Reproduce the mask comparison with Inkscape and Pillow:

```sh
python3 -B press.py build examples/undertow-short.json /tmp/silt-24
python3 -B checks/impression.py evidence/undertow /tmp/silt-24
```

V3 SHA-256: press.py `3ac7392e293f9e2d72614c50824dbc003ecc1b30c3f8c46873c7c324d732963c`, artwork.py `3fc2b9681dc5ec6a9fe65dcc3ffc62313c9cc42524d6629f94a30842c1a2da7a`, score.py `7f28e717ef9347820efda699365a6200bb6c48bd252f5414bb609d0b443f36d4`.
