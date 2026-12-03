# Pioneer Lawn gameplay review

## Blind first look

I opened the 1280 px desktop and 390 px mobile renders before reading the rules or source. The desktop shows the blue ball beside a ringed red ball and a lit red choice. The immediate action reads clearly even without knowing croquet. I could see hoop 1 points right and hoop 2 points up, and suspected yellow would be the stepping stone after red. I could not tell which of the two displaced balls needed to cross the first hoop. The mobile image starts one stroke later and the lawn note tells me to send blue to D5 before going through. The destination controls continue below the visible screen, so I would scroll at this point.

## Reviewed artifact and play

Independent gameplay reviewer for P09, frozen at `5ef6c035c8fa55420c6756aa299359a8d7a8d233`. Following the blind read, I played all three rounds in Chromium at 390 × 844 using the delivered controls. I reviewed the engine, renderer, UI, level data, manual, brief and design notes. I chose landing pairs directly, including alternatives to the demonstration.

| Round | What I did | What happened |
|---|---|---|
| 温室草坪 | Hit red, send blue D5/red C4, pass hoop 1. Hit yellow F5, send blue F4/yellow I5, pass hoop 2. | Won in six strokes. I stepped to the final replay frame and back. The frame showed blue F3 and the earning stroke. |
| 河岸折返 | Compared blue D5/red C6 against blue D5/red F5 from the same position. | With red C6, I passed the first hoop and the game immediately ended at E5. Undoing the gate once returns to before the gate. Undoing a second time restores the split that caused the loss. Sending red to F5 instead let me borrow it again and finish in six. Refresh preserved the result. |
| 长堤巡回 | Used red to reach yellow, sent yellow to E5 for the first gate, then H5 for the second. Switched from yellow to black for the northward break. | Completed four hoops in 16 strokes. The UI announced all three courses cleared. I also ended a break voluntarily during a mandatory split and recovered that split with undo. |

## Findings for revision

1. **The live scorecard omits the striker's coordinate.** On a clean third course, the court accessibility snapshot lists red B6, yellow D5 and black H3. Blue A6 exists only as canvas pixels. The opening replay is disabled. A reader navigating by text can choose the offered target but cannot reconstruct the full four-ball position or judge the initial approach. Show the current blue position in the live card through normal, split, and end phases. A test should read A6 in the opening live view, then the new coordinate after a split without opening replay.
2. **The mobile lawn note keeps prescribing an expired first-hoop move.** After the first-round red C4 / blue D5 split and gate, the score says 1/2 and yellow F5 is the only reachable ball. The note placed above the mobile controls still says to send blue to D5 and follow the first arrow. It repeats even after the 2/2 result. Scope that instruction to the opening or replace it with guidance about the actual current hoop and next reachable ball. Recheck both the live second hoop and the terminal state.

The difference between losing with red C6 and winning with red F5 directly demonstrates the intended break-building mechanic. The controls, credit renewal, loss, undo, persistence and completed replay worked on the paths above.

Run `exercise.py <frozen-project-directory>` with Python Playwright and Chromium. Recorded browser output and the accessibility snapshot are in [actual-play.txt](actual-play.txt). Baseline verdict: changes requested.
