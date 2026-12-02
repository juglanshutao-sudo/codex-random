## Blind screenshot observations

I inspected the supplied desktop and phone images before opening the repository, author notes or review guide.

Desktop image SHA-256 `edca84a1c40a6546f44bd48cd0026097d7363a9390a8b999ba321e65fce8d6c5`. Phone image SHA-256 `1bcd564b05792843f82c0607f857ef2f30b3c6a7c6e1afd31834b28bf840b2d4`.

Four color-coded dancers, their phrases and a sixteen-count grid make the authoring model legible. The stage's blocking, costumes, floor and light read as a rehearsal illustration. The selected arm drop matches the highlighted inspector, where I would try the Start from menu to change what another dancer follows. The 'B follows A' stage badge and movement-triggered phrase count suggest real dependencies, although the visible grid alone doesn't show which movement causes the follower to enter. The mobile layout keeps stage, transport and score together before the inspector. Its score clips after count seven and doesn't visibly advertise how to reach later counts. The tiny stage labels on the phone are hard to read at this scale.

## Independent authoring and implementation review

Reviewer `/root/visual`, independent of the P10 author. Reviewed `389f6457b49bb89ab818c3ab576755fba95e8dd5` from its private `git archive`. The blind image hashes match the reviewed archive. I read the README, design/stage records, examples and evidence, and inspected scheduling, geometry, gesture rendering, storage, import and export code.

- Ran `node tests/score.cjs`, `python3 tests/probe.py` and `CHROMIUM_PATH=/usr/bin/chromium python3 tests/browser.py` over loopback. All passed. The model suite verified 500 seeded scheduling graphs. The probe reproduced 1/3/6/9, 2/4/7/9 and the independent D entry at 9 in a blocked cycle. The browser suite covered mobile editing, floor placement, reopening JSON, sheet and animated loop, malformed input preservation and close-pass inspection. Recomputing the supplied crossing produced count 4.630943396 and separation 2.541077620 floor units.
- Independently authored **Across the diagonal** at 120 BPM in Chromium 156.0.8078.79 using the four clock-based unison phrases. I linked B to A, C to B, D to C and set waits 2, 1 and 0. Entries became 1/4/6/7. Changing B's high reach to half turn moved only downstream entries to 8 and 9. I played and paused the result, changed D's destination to 64,37, inspected it in floor view, saved JSON and reopened both exports from local HTTP. The cast sheet lists entries 1/4/8/9 and the animated SVG declares an 8 second loop. Seeking its actual viewport from 0 to 1.75 seconds changed screenshot SHA-256 from `d2b0997b3758fbf47a07a9ca59f40159e648ada1712f948d35df179f7a64651d` to `a8ab602a8c73fa72e32ef21ece28d0ba4d39956d48190cfa44c28542677d57a9`. Deleting B disabled playback and exposed C's missing source and D's waiting state. Reopening my JSON restored the complete playable relay.

### Open finding — recovered draft can be lost without confirmation

**Blocked at this commit. Owner P10.** After reopening the score, I changed D's destination X to 65 and renamed it “Unsaved rehearsal.” Reload restored those unexported edits. Choosing the Broken circuit study then produced zero replacement confirmations. After a second reload, the only browser draft was Broken circuit. The same replacement after editing within one page session asks before discarding the edits. A recovered draft can contain the user's only copy.

In `studio.js` lines 6–8, startup loads the draft, then initializes `draftChanged=false`. Both Study and Open at lines 152–155 consult that flag, and `load` overwrites local storage immediately. Preserve the dirty/recovery state, or conservatively treat a restored custom score as needing replacement confirmation. Verify declining and accepting both replacement paths after a reload. The authoring/geometry/export evidence above stands independently of this durability issue.

I inspected rendered Chromium output and examples. Physical dancers, human interpretation, cross-browser compatibility and the commercial reference products were outside this review.

### Retest — recovered draft protected

**Approved at `ad6656c66df4ebc5f80b3c5b4a63acfad3428786`.** I archived the revised project into fresh scratch and reran `CHROMIUM_PATH=/usr/bin/chromium python3 tests/browser.py`. The restored-draft checks and the prior browser authoring, export and mobile checks all passed.

I also drove a separate Chromium session against this revision. For each replacement path (built-in study and imported JSON), I edited a custom title, reloaded and confirmed that its draft still had unsaved edits. The first attempt showed a dialog. Declining preserved the title and dirty state across another reload. On the second attempt I accepted. The replacement title survived reload with a clean state. I seeded the previous bare-score storage format with a custom title and reloaded. Cancelling import preserved that legacy draft. Editing migrated it to the versioned local envelope, and Save score exported ordinary portable score JSON. After reload, the saved document and a subsequent clean imported score could be replaced without extra dialogs. The independent run observed five confirmations exactly. This closes the previously reported data-loss case.
