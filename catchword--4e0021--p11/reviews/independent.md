# Independent review · Catchword V1

Reviewer /root/flash, 2026-12-02 UTC. No role in development. Reviewed immutable subtree 2eda441216964cbe8121e7afbedf427fca15f8a0:catchword--4e0021--p11 from /tmp/p11-flash.bdeyNg on Debian Linux, Chromium 156.0.8078.79, Python 3.12.14, Playwright 1.62.0 and Node 24.22.3. Scope includes initial visual experience, independently playing a dossier, portable casebook, failure modes, references and reproducibility.

## Screenshot-first observations

Before inspecting the implementation, README or solver output, I opened the three actual retained PNG files (desktop, mobile and filed) and wrote observations to a temporary blind-notes file. The twin leaves and common gutter make the physical fold legible. The selected sheet has a left stripe plus shading. The distinction between turning a sheet and reversing the fold was worth testing. In the filed state the cited observations remain visible alongside the story ending. The mobile view requires a long scroll to file and uses small face and position labels. It keeps both pages attached on screen. This pass used the supplied literary deduction goal and screenshots, and was not an external player study.

## Fresh play and exports

```sh
d=$(mktemp -d /tmp/p11-flash.XXXXXX)
git archive 2eda441216964cbe8121e7afbedf427fca15f8a0:catchword--4e0021--p11 | tar -x -C "$d"
cd "$d"
node verify.cjs > /tmp/p11-flash-solver.txt
cmp /tmp/p11-flash-solver.txt evidence/assemblies.txt
python tests/browser.py
```

My separate Playwright run used a fresh, randomly assigned loopback HTTP port. I captured the starting desk at 1440×1000. Before running the author's script, PIL ImageChops.difference gave an empty bounding box against the retained desktop screenshot. At 320×680 I inspected a fresh full-page screenshot of the Pilot House, Keel inside face. The viewport and document measured [320,320] CSS pixels. The two leaves, tray and filing controls remained readable without horizontal scrolling. At this width the guide and observation anchor wrap to two lines. After that independent pass, the author’s keyboard-only Bell filing and 390px mobile acceptance script also passed.

To reproduce the independent play, select Salt Staithe. Use Tab and Space to turn the sheet and check folds. Turning left the reading-order strip unchanged. Check folds identified “A common opening” as conflicting. Select Comb, move it Outward once and Reverse fold. Select Crane, move it Outward once and Reverse fold. Check folds then reported agreement. Mark Joss's account and attempt to file to see the opposite-order feedback. Mark Mary with her deposition and the common-opening observation to see the insufficient-evidence feedback. Exchange the common opening for the K ii signature, then file. Mary Hake's account and the door-sheet ending appeared and remained after a fresh navigation/reload.

I exported that successful case through the real browser download control. A new mobile browser context first opened the Blue Names and turned Keel. Importing the downloaded JSON restored Salt and Mary's filed resolution. Changing just the salt witness to index 1 in a copy of the JSON made import reject the inconsistent finding, leaving the genuine Mary case available. No uncaught page errors on the desktop path. The stored enumeration output reproduced byte for byte. The three unique assemblies, and four, four and 24 admissible bindings under their sufficient citation pairs, are testable in the project verifier.

## Finding for V2

Both native dialogs have an empty accessible name. On desktop, activate Field guide, inspect Playwright's `page.locator('dialog').aria_snapshot().splitlines()[0]`, press Escape and repeat for Casebook. Both roots read `- dialog:`. Their visible headings follow as separate descendants. A screen-reader user entering the modal lacks the requested panel's name on the dialog itself. Set aria-labelledby on the shared dialog and give its current visible h2 that ID in both render paths. Retest named-dialog lookup before/after importing and after switching panels. This needs a focused accessibility correction. The two game filing paths, export restoration and screenshot comparison already reproduce on the frozen revision.

VisColl describes gatherings built from connected bifolia and possible singletons. This game explicitly models intact bifolia. TEI distinguishes signatures from catchwords and gives a quire-end example; the game identifies the leaf-to-leaf marks as a fictional printer's practice. Code and data are local, the project includes its MIT license, and the optional Playwright verifier uses the installed browser. Full historical reconstruction, assistive-technology listening sessions and browsers other than Chromium were outside this test. [VisColl](https://viscoll.org/collation/) · [TEI §11.3.7](https://www.tei-c.org/Vault/P5/4.11.0/doc/tei-p5-doc/en/html/MS.html#mscw)

Disposition: the literary reconstruction and portability workflows passed. Close the accessible-name finding against a new snapshot.
