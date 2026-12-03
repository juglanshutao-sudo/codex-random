# Iterations

**V0 — boundary loss.** Executed `node checks/spike.cjs` before building the writing desk. Four cases reconstructed whitespace, repeated words, punctuation, astral emoji, accents and blank lines exactly after JSON serialization. Three invalid divisions were rejected. [Actual output](evidence/v0.log)

**V1 — from the writing desk to a broadside.** Executed `python checks/browser.py /tmp/d79-p16-v1` with Chromium 156.0.8078.79, using a fresh ephemeral browser context on each run. Desktop keyboard operation produced the six-line English edition and an A4 PDF. The script checked its text layer. A second poem was authored via the form, saved and reopened in a fresh touch context. Its new ending is “心！”; the recovered source is “河心。” on its own stanza. Opening a malformed JSON document left the active writing intact. Shortening the source to two units and restoring its four lines recovered the revision. [Actual output](evidence/v1.log)

Desktop and narrow views were captured and opened by the implementer. The proof shows both readings and the English attribution on one page. The phone can select the source coordinate by touching an ending. An initial capture included the temporary native tap highlight; the repeat capture waited for it to fade. A managed-browser policy blocked the initial file URL test, so the repeatable check uses the loopback server documented in the README. [Desktop](evidence/desktop.png) · [Phone](evidence/phone.png) · [Proof](evidence/proof.png)

These are implementation checks. The coordinator owns independent review and subsequent rounds.
