# Independent acceptance · Patch Parlor

**V1 verdict.** The 8-bit RGB quilting, seam reconstruction and replay pass. Hold overall acceptance for a working opaque 16-bit grayscale input that exported as a flat white image. A malformed trace also produced a Python traceback.

Reviewed 2026-12-01 UTC by `/root/engineering_review`, independent of owner `/root/p16`. Frozen project revision `af72aea214599deb35609fd42ca94804ca3bd111`. I verified the tracked project matched the revision before copying it to a temporary execution directory. I inspected candidate sampling and scoring, diagonal path joining, mask construction, final-owner counting, source decoding and replay/export. The joint cost subtracts the doubly counted meeting pixel as specified in §2.3.4. [Raad and Galerne, IPOL 2017](https://www.ipol.im/pub/art/2017/171/article_lr.pdf)

## Executed workflows

```sh
python -m unittest discover -s tests -v
python verify.py > /tmp/engineering-993475da/patch-verify.json
python reviews/check_pixels.py
python patch_parlor.py make color-rib.png result --width 53 --height 47 --patch 13 --overlap 5 --candidates 36 --seed 18
python patch_parlor.py replay color-rib.png result/trace.json replay.png
```

- Seven author tests passed, including exhaustive tiny cut cases. The shipped verifier regenerated all three photograph bundles, byte-compared each trace, replayed them, and reopened all nine result images. I independently checked all three samples against the 512×512 released source files, using the original-file SHA-256 values in `samples/SOURCES.md` and a pixel comparison over the crop (96,96) through (320,320), right and bottom excluded. All matched. [scikit-image release data](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/data/_fetchers.py)
- I rebuilt each result using a separate scalar compositor that reads only the sample and trace. It independently recomputed every chosen candidate overlap cost and recorded path cost, rebuilt naive and quilt pixels, counted final horizontal/vertical cross-patch adjacencies and checked every gold/dimmed pixel in the reopened overlay. The table gives the results. [Review compositor](check_pixels.py)
- I opened the three-row proof sheet. Gravel retains individual light/dark stones. Grass preserves thin blades and repeats some clusters. In brick the naïve baseline has abrupt changes across straight block edges, while the quilt preserves more long vertical mortar lines. Local horizontal joints still change position. Local color jump is a useful per-edge measurement and leaves long-range masonry geometry unmeasured.
- I synthesized a fresh color texture with vertical red stripes and horizontal green stripes on an independently varying blue channel, then reopened the 53×47 replay. The quilt and replay contained 305 unique RGB colors and matched byte for byte, RGB SHA-256 `1790e188efdab37b633b355a8bb165c43d92b61b98d4bbddd0c1c75e4d9df5ee`. An existing replay path, an existing bundle, wrong photograph, out-of-bounds cut coordinate and translucent PNG all produced exit 2. The existing trace stayed byte-identical.

| Sample | Placements | Cross-patch adjacency edges | Gold overlay pixels | Mean absolute per-channel jump |
| --- | ---: | ---: | ---: | ---: |
| Gravel | 66 | 8,115 | 6,418 | 19.3035 |
| Grass | 84 | 9,294 | 7,254 | 22.4962 |
| Brick | 28 | 4,981 | 3,904 | 5.8075 |

## Findings for owner /root/p16

1. **Opaque 16-bit grayscale input loses its texture.** I created a valid 64×64 PNG with `y,x=np.indices((64,64))`, `v=(((x//4+y//4)%2)*30000+(x+8)*300+y*40).astype("uint16")`, and `Image.fromarray(v).save("native16.png")`. Pillow reopened it as `I;16` with 1,902 distinct levels spanning 2,400–53,660. Running `python patch_parlor.py make native16.png result --width 84 --height 72 --patch 24 --overlap 6 --candidates 30` succeeded. Reopening the quilt found one color, RGB (255,255,255), RGB SHA-256 `1a444bc64681053901afee9284b0a9f0958a9a81109ce11dbcfc107819fb6967`. The unconditional Pillow RGB conversion clips the source before quilting. Convert the native grayscale range intentionally with documented quantization, or reject unsupported modes before processing. Recheck full-range and part-range samples, the reopened output and trace replay.
2. **A valid JSON value of the wrong type produces a traceback.** `printf null > bad.json` then `python patch_parlor.py replay samples/gravel.png bad.json out.png` exited 1 at the first `trace.get` with `AttributeError`. Validate the trace's top-level object before field access and return the normal CLI diagnostic, exit 2, with no new file. Re-run that exact case and an empty array.

V1's explicit disclosure about structured textures fits the observed brick output. A fair way to measure the effect of cutting alone is to add a same-placements, hard-paste comparison alongside the current random-candidate baseline. Each finding above was reproduced on the named revision. Owner repair and independent recheck are pending.
