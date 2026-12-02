# P11 · 打烊之前的两张嘴 · independent performance and print review

Reviewer task `/root/visual_review`. I opened the five corrected standard-edition PNGs before consulting the proposal or source. The targeted reader has one A or B page and a partner holding the other. A reader of the full score needs to follow overlap and unison across three scenes.

## Blind image inspection

The separate readers have one page each. Each page identifies the role, gives the same four-beat lead-in and restatement procedure, then groups the two meetings for each of three scenes left to right. In each cream panel, red 发令 or 听令 distinguishes who gives and who hears the named cue. The shared breath time and unison line appear immediately beneath it. For example, both pages put the customer's three-beat 这道长。 at 075, the breath at 078 and 水也有一道。 at 079 for five beats. On A’s sheet the line is a listening cue, on B's it is a speaking cue. In the final meeting the shopkeeper gives the signal at 117, and both enter on 到这儿了。 at 120. Both pages include the recovery instruction to repeat a missed cue.

The full score uses one page per scene. Simultaneous independent phrases align across the vertical dividing line and keep their own durations. It gives each shared line one highlighted entrance below both voices. In meeting 04 A begins at 060 while B rests five beats, then both align at 070, when A rests and B enters. The scene artwork moves from a door crack through a rubbing to a roll, matching the unfolding action. The absence of a second page turn during either performer's individual part makes all six meetings visible in one place. All five images have readable margins and unbroken cue panels.

| Directly inspected image | SHA-256 |
| --- | --- |
| `standard-full-1.png` | `1e89d900b53f45505519b6df677cc22665e0fb9b45a9047f4d9503eb2e9a1106` |
| `standard-full-2.png` | `c22a13470ec97ea1cc45d78eb990816cd36ae999e4e84551056f853f1ca5a212` |
| `standard-full-3.png` | `30f0befa1be0dac3bd0d861c1d1ae25f662a17954a832798200aa911ffa6a14f` |
| `standard-A-1.png` | `42819c8939c062e28dc47d3bd764c38fd27520785778c79dac78b1e1fd2a9f95` |
| `standard-B-1.png` | `3ff97b614968b374cecbcb748d5eb0fa0461f63df9b3e38a9e9bfaeeb8bc0f95` |

## V1 independent rehearsal

Frozen commit `e8081914241ed38a272116e7317c20feca019c1f`. I built a separate beat clock directly from the issued A and B PDFs for each edition. Each role accounts for every beat from 1 to 124 exactly once. The calls at 14, 33, 53, 75, 97 and 117 occupy the same interval on the partner’s page, with complementary speaking and listening labels. Each is followed by one shared breath. The unison lines begin at beats 17, 36, 56, 79, 100 and 120, and each occurs once in the interleaved master. At 72 bpm the scored piece lasts 103⅓ seconds plus its lead-in and optional pauses.

In the original, the shopkeeper’s 「那年水进来」 starts on 60, giving the visitor’s height mark a second meaning when the voices join at 79. In the variation, the visitor’s 「我头顶那根线」 begins at 60, so the listener encounters the personal memory first. I checked both role readings, the two chronological readings, each of the five regenerated text editions per variant, and the PDF page counts. Re-rendering the final standard PDFs produced exactly the five SHA-256 values above. The supplied five score tests passed. An independent corruption replacing B’s closing shared line caused the rehearsal CLI to exit 2 and identify 第3场 第2段, printing both conflicting lines.

```sh
cd /workspace/review60/V1-P11
python -B /tmp/review-60-visual-P11/duet_probe.py "$PWD"
python -B -m unittest -v test_score
python -B verify.py --edition edition --images /tmp/review-60-visual-P11/renders
sha256sum evidence/print/standard*.png /tmp/review-60-visual-P11/renders/standard*.png
```

**Disposition** — accepted for the two printed roles, the full score and the alternate entrances. This was an independent single-reviewer reading plus a machine rehearsal from the released role PDFs. Human duet pacing, recovery after a real missed cue, and physical printing remain untested.

## Final V3 retest

**Accepted at `d5714aa1df0648c7c677f69a36159dc9a1e8b671`.** I opened both new partner-practice sheets. Their six cells give each player’s role and scene, a large spoken cue, the answer number, the breath and common line, then the listening role’s first action after the join. The lower-right cell illustrates the variant with an audible consequence. After 摁住。 and 别让纸滑。, the standard guest part rests for five beats at 060, while the variation begins 我头顶那根线， on the same beat. The final 量量。 cell closes the performance. The two sheets carry their edition names in the running head. PDF SHA-256s are `9f6f2710673cb12cea834daa0243038de312fe0557287e37d5dcf0525424fa6d` (standard) and `aee61b48a471a581335ae077c0f970007982f26ef396b5fdbd5491bce0922657` (variation). My fresh renders exactly matched both final practice PNGs, SHA-256 `fd59e2601c2b7b7c472de87d443049b6dadcec8db7533d0f7663b97ed5afa520` and `318ee9d6540bb0231f01aefa4eb7e7a265642886e642c5ffc1e118ed2430ed1b` respectively.

I answered the actual interactive drill for roles A and B in both editions using a transcription from the practice pictures. Across four sessions, all 12 correct cue responses advanced. In the first question of every session, a deliberately wrong answer allowed retry, asking for the answer still required a response, then the correct pair advanced. The printed standard and variation follow-through at 060 matched `--heard 摁住` in both editions. I reran the original independent part-PDF clock probe. It still verified every beat, cue pair, shared entrance, and the V1 conflicting-line rejection, and all ten reading exports regenerated identically. The nine supplied unit tests also passed. This was a scripted two-role rehearsal and visual check, with the same physical-performance limits as V1.

```sh
cd /workspace/review60/V3-P11
python -B /tmp/review-60-visual-P11/duet_probe.py "$PWD"
python -B /tmp/review-60-visual-P11/practice_final.py "$PWD"
python -B -m unittest -v
python -B verify.py --images /tmp/review-60-visual-P11/v3renders
cmp evidence/print/standard-practice-1.png /tmp/review-60-visual-P11/v3renders/standard-practice-1.png
cmp evidence/print/variation-practice-1.png /tmp/review-60-visual-P11/v3renders/variation-practice-1.png
```
