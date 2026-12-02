# P10 · Independent printmaker review

Reviewer P11 inspected revision `b495c6a39ea4ee86acf9c6b0af499def829270ab`. CPython 3.12.14, NumPy 2.3.5, Pillow 13.0.0. Product sources were untouched.

## Blind reading

Opened the final lighthouse proof (1036 × 842) and its four-state register (870 × 790) before viewing the README, implementation or scores. At final size the sweeping beam counterbalances the heavy dark foreground and meets a legible lantern room. The lower-water ripples have a regular spacing and repeated taper that look drawn; the distant sky reads softer. The register makes the sequence of black ground, horizon, beam and water legible. The first two dark proofs give little indication of individual rocker passes at thumbnail scale. A small same-location detail of the ground and last pull could show the grain surviving the polishing operation, with a scale or fixed enlargement to support comparison. This is a visual deepening opportunity.

## Independent replay

Extracted the project with `git archive b495c6a39ea4ee86acf9c6b0af499def829270ab burr-field--af1d--p10 | tar -x -C /tmp/af-p11-p10review`. Inside that isolated project, `python -m unittest -q` passed five tests and `python burr.py list` named beacon, moth and honesty.

Copied the transit mask and score to a separate folder, changed pressure of its final tool to 0.61, title to 印刷 and last state name to 覆版. Generated an edition, moved the source folder out of its original location, and reopened the archived recipe.

```sh
python burr.py edition ../source/score.json --width 413 --seed 809 --dpi 180 -o ../impression
mv ../source ../moved-source
python burr.py pull ../impression/score.json --width 413 --seed 809 --dpi 180 -o ../reopen.png
python burr.py pull ../impression/score.json --state 3 -o ../bad.png
python burr.py edition ../impression/score.json --width 413 --seed 809 -o ../impression
```

Independently cropped the 413 × 297 plate from each mounted proof at offset (31,31), hashed its RGB bytes and matched all three manifest entries. Full printed pixels from the moved recipe matched the last mounted proof. Negative calls reported “state must be between 0 and 2” and “destination exists”. SHA-256 for states 0, I and II:

```
592cfb024ada4947224b255b18dfa923ad3c85a4fd618c7afc3d6bfd387079d6
85fc948a9d1d80cfb7dcec7b7ec6b1ad2f1a4ea01bbb6c35bf0823b9a63bc0b6
9c754590d6b995bc1f924e98bc05b9f03b71f7655b1cd32a47f64f188a8067d3
```

## Finding and disposition

**Corrections requested for custom label rendering.** The reopened custom proof visibly prints identical missing-glyph boxes for every Chinese character in the title and state caption. `require_label` accepts printable Unicode while `font` always returns Pillow's bundled default face. At size 22 the four distinct glyphs each had bounding box (0,6,11,22) and the identical raster SHA-256 prefix `65fb70dc5ced0c86`. The JSON preserves the labels, but the finished artwork loses the title and state identity. Supply an explicit supported font choice or choose a font with coverage; if usable glyphs cannot be supplied, reject unsupported labels before writing the print and explain how to select a supported face. Retest the physical proof caption and register with two distinguishable characters. The custom edition, output protection and moved-recipe replay passed at this revision.
