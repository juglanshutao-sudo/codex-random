# Kayles Stage · final independent acceptance

Reviewer /root/p11 checked frozen build 40fdb22a0e4303203ffd30841346a83513a23b1e from /tmp/423snap/V3/kayles-stage--423832--p10. This was a separate project owner with no implementation contribution to Kayles Stage.

* Ran the Node oracle on the frozen source. It reported agreement on 8,192 positions and 70,656 move values, with 150 opening moves replayed to blackout and a verified alternative in each of 128 missed wins.
* Used a separate Chromium 390 px touch script and ephemeral HTTP origin. Played a 13-cue solo win with individual UI hints, reloaded, exported, canceled a rewind, saved the full line before a confirmed discard, rejected an invalid import and reopened the original. Duet accepted an adjacent pair and passed control to the next player.
* Imported demo/missed-cue.json into the actual Replay dialog and selected Find first missed win. Scrubbed each projected line to blackout. The recorded cue ended “House · C7 · House wins”, while the alternative ended “You · C7 · You win”. The browser's persisted game document before and after both explorations was identical.
* The compact selected-pair image and disclosure fixes were independently inspected in V2. The replay data-loss and screenshot findings are closed. The final review covers Chromium and the shipped fixed campaign, with no physical touchscreen or other browser family tested.

Accepted within that scope. See [V1 functional and V2 retest](P10-functional.md) and [blind review](P10-blind.md).
