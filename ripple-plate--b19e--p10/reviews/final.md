# Ripple Plate · independent final revalidation

**Passed** at `58f66335b3107caeb0aa9d9f078d44024f893eab`. Reviewer `/root/p09` did not implement Ripple Plate. I read the original independent report, opened all four final captures, and ran the core and browser suites from a temporary archive of this exact revision. I used a separate Chromium session and independent NumPy/Pillow calculations for the checks below.

| V1 issue | V3 revalidation |
|---|---|
| Fractional controls and cross-axis drift | I imported wavelength 17.6, source phase 13.7 and Y=20.056. Both live range inputs matched the recipe. I changed X from 47.125 to 80.875, downloaded the recipe, and compared the entire object. The untouched coordinate and both fractions were exact. |
| Incorrect ink type accepted | Importing a one-element array in the ink field showed the error. The following downloaded JSON still equalled the previously edited recipe. |
| Narrow-screen feedback | The 390px full-page capture shows a small proof above the wave controls. The actual scrolled capture shows that proof and the return button alongside the focused source-phase slider. The browser rerun changed the proof pixels after a keyboard adjustment, tapped the return control by touch and checked that the large plate re-entered view, with no horizontal overflow. |

I inspected the full-colour desktop and monochrome crest captures. They show the same identifiable contour groups, consistent plate boundaries and the selected proof mode. In the mobile capture all three pins and their corresponding source controls are legible.

**Digital print registration.** I decoded the committed ZIP and a fresh ZIP exported during live animation from a different two-source Night recipe while the trough-only preview was selected. The live export froze angle 50.41850000000001° from the initial 27.5°. The displayed frame then held still and the bundled recipe matched the frozen JSON. Each archive passed CRC validation and contained both 1800×1200 films plus its recipe. The two coverage arrays had no overlapping nonzero pixels. For each export I independently composited the inks over the recipe paper, compared all 2,160,000 pixels to the respective full-colour PNG, and measured a maximum per-channel error of one. A direct analytic wave sum also confirmed the expected sign and coverage at 941,074 interior pixels of the committed example and 887,723 of the fresh export.

`node tests/core.cjs` passed 540 independent direct sums, cancellation and mirror cases, recipe round trips and seven malformed inputs. The packaged browser suite passed on Chromium 156.0.8078.79. The outstanding findings are closed for this revision. The registration evidence measures digital files. Physical press alignment, ink and paper response, other browser engines and physical phones were outside the run.
