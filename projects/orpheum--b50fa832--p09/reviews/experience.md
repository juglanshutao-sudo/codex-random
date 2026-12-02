# Understudy at the Orpheum · independent experience review

Independent reviewer `/root/r_visual`, task `experience`. The blind inspection preceded the source handoff. I opened the actual screenshot files with the image viewer, then copied the specified snapshot into a scratch directory for the commands below. Review period 2026-12-01, with command checks at 18:25 UTC and 18:54 UTC. Debian 13, Python 3.12.14, Node 24.22.3 and Chromium 156.0.8078.79.

Task `20261201-b50fa832-P09`. Source SHA `cd871a80b4fa90b2d5117c95e4d71b51cbd047ba`. Exact input `/workspace/scratch/review/cd871a80b4fa90b2d5117c95e4d71b51cbd047ba/orpheum--b50fa832--p09`.

**Blind inspection.** I opened `evidence/desktop.webp`, `mobile.webp` and `curtain-call.webp`. Stage zones clearly identify actor, chair and light, alongside the current cue and red GO. The curtain call communicates completion and gives replay/restart controls. Mobile stacks the stage, dialogue, prompt and staff controls ahead of GO. GO begins about 1,040 pixels down the supplied 390-pixel-wide image, and the upcoming cues sit below it. The last light button wraps. Disabled buttons and the slash progress marks are faint. These are navigation and legibility preferences; none alone demonstrates that a command is inaccessible.

**Game rules, saved half-beat and both ending types — PASS.** I ran `node tests/game.cjs` and `python tests/spike.py` from the copy. All six numbered variants reached 18/18 and 3/3. The prototype's greedy solution missed two requirements on its sixth beat. For an additional check, I started mirrored show 5, applied `cl,book`, wrote `JSON.stringify(g.pack(state))` to disk, reopened with `g.restore(JSON.parse(...))` and checked pending commands and crew. Raw output: `seed 5 pending [ 'cl', 'book' ] used [ true, true ]`. Calling only GO twelve times on a fresh show 5 yielded `loss 12 0 [ '角·船夫', '台词×1' ]`. Restoring the sixth supplied full-performance action list yielded `win 18 3 票我留下。船你拿去。明早，我自己走过桥。` A nonexistent command produced `未知指令`. These are engine calls with real disk serialization, not clicks or browser storage claims.

**Save-file validation — FAIL, medium.** A truncated file that retains a version and legal actions but loses its scenario silently becomes a show-1 record. An import can consequently show a successful validation and offer to replace the current show with a different scenario. The UI still asks for confirmation. Reproduction from the reviewed directory:

```sh
node -e "const g=require('./engine');console.log(g.pack(g.restore({version:1,actions:['go']})))"
```

Actual output: `{ version: 1, seed: 1, actions: [ 'go' ] }`. The loader in `app.js` passes parsed JSON to this same function. Validate that a saved `seed` is explicitly present and is an integer from 1 through 6 before replay. Keep the default for opening a new show. Add the truncated-file case to the load tests.

**Game control experience — UNVERIFIED independently.** Keyboard shortcut, focus restoration, touch play, upload confirmation, native download and per-beat browser transcriptions still need independent interaction on this build. The source implementation of these operations and the supplied authored evidence do not establish a personal rerun.

**Independent live browser check — BLOCKED.** Python Playwright attempted a local-file-only run under the default sandbox. Chromium exited before opening a page with `setsockopt: Operation not permitted`; disabling crash reporting produced `sandbox_host_linux.cc:41 ... shutdown: Operation not permitted`. Automatic review rejected the additional network permission because the approval service's usage limit had been reached. The managed browser separately blocked the local-file protocol. No independent touch, keyboard or focus outcome is attributed to those attempts. The screenshot observations and independent non-browser checks below stand on their own.
