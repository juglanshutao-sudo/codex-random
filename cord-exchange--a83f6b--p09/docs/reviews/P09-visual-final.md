# Cord Exchange — independent frozen recheck

Frozen commit `054289f858d4b6bf41ec82877cdad407a9b5d98a`.

## Image review before inspecting the revision

The archived desktop and phone screenshots now visually join the orange wires to both Pair A sockets. Pair B’s two blue plugs appear docked. The phone puts Ring subscriber alongside the prompt above the jacks, making the primary operation visible in the first viewport. The board communicates countdowns as brief “5b” or “6b” suffixes in small type. The phone dispatch comparison visibly distinguishes the player’s 24-beat run and first timeout from the 22-beat reference, and names the different first choices. The line “First timeout at beat 3” is clear even while reviewing beat 1. Active cords still cross the lower rows at some angles, but the labels sit over the lines.

## Frozen browser recheck

Extracted the named commit with `git -C /workspace/lab archive 054289f858d4b6bf41ec82877cdad407a9b5d98a cord-exchange--a83f6b--p09` into `/tmp/a83f-visual-final`. Chromium 156.0.8078.79 ran at 1280 × 850 with mouse and 390 × 844 with touch. Browser interactions were performed against a loopback server in isolated sessions.

| Check | Observed behavior |
|---|---|
| Original collision, touch | Market rush, fourteen waits, then answer Station. At beat 15 the slip requested Printworks, jack 06 reported Calling with ten beats left, and B was available. Tapping jack 06 now advanced to beat 16, answered Printworks on B and left both pairs On hold. Selecting A and tapping Printworks again returned “Printworks is busy” without advancing the beat. |
| Full play, replay and restart | Morning desk finished at beat 18 with 3/3 served and 0 missed. Market rush finished at beat 31 with 6/6 served and 0 missed. Both runs occupied both pairs, resumed after a beat-5 reload, showed the correct caller and cord assignment at recorded beat 1, and preserved progress after canceling restart. Confirmed restart reset the selected shift to 0. A shift change did not alter the other shift. The live pages had zero horizontal overflow and zero uncaught page errors. |
| Dispatch under two opening choices | Using the published action sequences as inputs, independently replayed each step via the jacks, cords and action buttons. Closing bell opened with Post Office at 11 beats and Station at 3. Station first finished 4/4 in 22 beats with 0 callbacks on desktop. Post Office first finished 4/4 in 24 beats with 1 callback by touch. The comparison at beat 1 named the player’s actual opener and reference opener; the touch route reported the first timeout at beat 3. Reload restored the completed shift. |
| Fresh visual inspection | Independently captured beat 6 on desktop and phone, with blue and orange cords simultaneously in use. Both colors reach the correct pair ferrules. Subscriber names stay visible above crossings. The phone comparison dialog fit inside its 390 × 844 viewport and showed the full 24/22-beat result. |

Commands were `python /tmp/a83f-visual-final/probe.py`, `python /tmp/a83f-visual-final/full.py cord` and `python /tmp/a83f-visual-final/advanced.py`. Supplied route lengths were validated through the UI. This review did not independently prove their global optimality.

Retained reviewer evidence: [desktop shift](visual-final-evidence/cord-1280.png), [phone shift](visual-final-evidence/cord-390.png), [phone dispatch comparison](visual-final-evidence/dispatch-phone.png), [collision harness](visual-final-evidence/probe.py), [full-play harness](visual-final-evidence/full.py) and [dispatch harness](visual-final-evidence/advanced.py).

**Verdict for 054289f858d4b6bf41ec82877cdad407a9b5d98a. Pass.** The previously inaccessible incoming action and its busy-line counterpart now both work. All three shifts completed through their normal controls. Coverage used Chromium touch emulation and mouse input. Physical phones, other browser engines and screen readers remain unverified.
