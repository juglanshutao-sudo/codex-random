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
