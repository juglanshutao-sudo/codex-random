# Bell Orchard independent review

Reviewer P11 opened both V1 screenshots blind, before inspecting the source, documentation or tests. Review target 99ef6ca4.

## Blind observations

At desktop width I can select one of three illustrated bells, read its note pair and delay, and place the selected bell in a dashed Strike cell. The illustrations and labels read as one control. The yellow label and tick identify Alder. The first four target circles show C at beats 1 and 5, G at 3 and E at 4. I can infer Alder belongs on beat 1 and Birch on beat 4. Playback and undo are easy to locate. The small footer is the first place that states the two-strike allowance; surfacing that near Strike would make the puzzle's constraint easier to discover.

On mobile the whole six-beat score fits and tap cells line up with target columns. The instruction visibly runs two sentences together at “beat.Fill”; repair the missing separation. The target rings and green inactive dots are close in size and both subtle; increase target weight or size and add an accessible text equivalent to each column. The legend is particularly small on this viewport. The compact “(+2)” is decipherable from the puzzle, but a first-time reader could take it for points; show “2 beats later” when a bell is selected or in the guide.

## Code and interaction checks

The unchanged V1 path matched 99ef6ca4 by git diff. I copied the project to /tmp/e903p11/bell, served that copy on loopback and ran node --test tests/engine.test.mjs and python tests/browser.py against it using Chromium 156.0.8078.79. The engine suite passed and the browser completed all six groves, reloaded the winning state, exercised keyboard/touch, invalid echoes, undo, hints, sound toggle and replay at desktop/mobile widths with no uncaught page errors.

The code and guide resolve two blind uncertainties. Clicking a bell already spells out the beat delay. Each score cell already has a pitch/beat/actual/target accessible name. The strike denominator is a target tally, not an enforced placement limit. Preserve those working behaviors. Fix the mobile instruction gap, strengthen the visual target rings against empty cells and consider promoting the strike tally as a compact goal indicator. P05 owns these refinements and should recheck at 390px. Actual loudspeaker output was outside this headless run.
