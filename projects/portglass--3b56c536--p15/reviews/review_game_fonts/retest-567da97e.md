# P15 Portglass independent final retest

**Verdict — PASS.** PG-1 is closed. The first three campaigns retain their unique targets, all five equivalent bonus layouts succeed, and the new trace displays the player's own proposed route. No project code or visual work was performed by the reviewer.

Reviewed by `/root/review_game_fonts`. Commit `567da97e9f5fd1e3f57ed0d079f3d75b761fab42`, project tree `2f1e678bedb13ef5ae4cdf6a80376cb44ae0df7e`, private clean git archive. Python 3.12.14, Node 24.22.3, Chromium 156.0.8078.79, Playwright 1.62.0 on Linux. The [V1 review](report.md) documents its blind visual inspection, full keyboard and touch playthroughs, acceptance matrix, source references and delivery review.

At requested widths 320, 335, 360 and 390, the measured document client and scroll widths now match exactly. The Rules control ends at x=308, 323, 348 and 378 respectively, all inside the requested viewport. I opened the dialog, used the chamber picker, probed, filled the sockets, and traced by touch at every size. I opened all three revised owner images and my new 320-pixel capture. The two-row header fits and the gold dashed overlay remains distinct from the fixed and proposed mirrors. [Raw viewport and UI run](retest-567da97e/narrow-trace.log) · [320-pixel mismatch](retest-567da97e/narrow-mismatch.png)

I compared every proposed layout from every port on every authored board, including alternate solutions. All 5,280 traces matched the independently computed boundary endpoints, reflection vector at each cell, adjacency and reverse traversal. In Chromium, an all-slash first-chamber proposal predicted port 11 from port 01 while the recorded exit was 03. I substituted a sealed answer in a separate test response that changed that observation to 11. The two SVG polylines, cell transcript and proposed exit were identical in both cases. Trace was disabled with an incomplete proposal, never changed the survivor count, and cleared on a subsequent socket edit. CLI forward and reciprocal traces compared correctly with the logged observation, and declined invalid or unobserved inputs. [All-layout trace check](retest-567da97e/trace.log) · [CLI transcript](retest-567da97e/cli.log)

The archived project’s verification suite passed. I also reran the V1 comparison with the independent endpoint/partition oracle; all 312 maps, 2,629 reachable hint rankings and accepted orientations still matched. The documented reference gap in inspecting wrong guesses is addressed in both supplied entry points. Platform scope remains Linux Chromium and emulated touch. [Regression output](retest-567da97e/verify.log)

From the archived project root, set `REVIEW` to the directory containing this report and run

```sh
python -B scripts/verify.py
node "$REVIEW/compare.cjs" "$REVIEW/oracle.json"
node "$REVIEW/retest-567da97e/trace.cjs"
python -Bu "$REVIEW/retest-567da97e/narrow_trace.py"
```
