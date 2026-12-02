# Stage ledger · MeterWalk

## V0 · falsify note-duration summation

Question: can a note sum diagnose this bar? Hand trace for the owned fixture, measure 1 at three divisions per quarter: cursors 4/3, 4, 4, 1, 1, 2, 4. A shorter cross-staff chord leaves the cursor at 4, then a partial rewind starts voice 2 at 1. The simple sum of note durations is 6q while the furthest point is 4q. `python3 evidence/v0.py` verifies these predictions. Limit: one coding pattern.

## V1 · score to located diagnostic

Product entry opens plain or compressed partwise MusicXML, checks exact offsets and writes a legible timeline or JSON. The OpenScore MXL was inspected via its container manifest and built-in creator, rights and encoding metadata. Its first voice has 2 divisions/q; opening, complete and ending bars contain respectively 1, 6 and 5 divisions. The expected part extents are [1/2, 3, 3, 3, 3, 3, 3, 3, 5/2]q twice.

- `python3 -B -m unittest -v` exercises 8 test cases.
- `python3 meterwalk.py fixtures/volkslied.mxl` emits 18 rows, 0 errors and 4 boundary reviews.
- `python3 meterwalk.py fixtures/desk.musicxml --timeline` exits 1 with 2 errors: missing 1/2q in m.2 and 1/2q overflow in m.3. Its m.1 voice 2 has one informational leading gap.
- Existing boundary: a divisions change inside a measure stops analysis with a located input message. The single-score inspection does not estimate error prevalence or establish editor time savings.

## V2 · 部分乐器校对

评审在包含独立谱表拍号的 P2 上复现了 P1 选择也被阻止的问题。专项修正把乐器选择提前到各 part 的语义解码之前；仍从选中乐器首小节开始追踪 divisions 和拍号。实际混合样本选择 P1 得到结构化报告和预期退出码 1，选择 P2 对不支持输入仍给出定位并返回 2。9 项测试通过。

## V3 · measure-local score-order divisions

**Reference gap.** V2 rejected the new two-voice fixture at the first mid-measure change with exit 2. The LilyPond 2.26 regression suite describes such a change in 03c. W3C defines attribute changes in score order and requires forward/backup moves to stay within a divisions interval. The V3 acceptance cases were two complete 4q bars on upstream 03c, three legal segment-wise rewinds, rejection of a single crossing in each direction, a chord member at a scale boundary, and a declaration serialized in a later voice.

**Changes.** Built an exact map of score positions and units from the encoded duration counts. Each declaration is checked against its reconstructed cursor. When a sustained note spans a scale boundary, its source duration is interpreted at onset; a chronological replay can recover declarations obscured by such a note. Backward moves at a boundary use the scale immediately to its left. Forward moves use the right side. The last scale in score time persists into the next measure. Text and JSON timelines expose the source duration and scale for each conversion. Illegal crossings stop at the identified child with code 2.

| Actual replay | Observed result |
|---|---|
| `python3 meterwalk.py fixtures/divisions.musicxml --timeline` | m.1 extent 3q, final cursor 0q; the split rewinds go 3 → 3/2 → 1 → 0q. m.2 inherits 4 divisions/q, extent 3q. No findings. |
| `python3 meterwalk.py fixtures/divisions-late.musicxml --timeline` | Later declaration applies at 1q in the first voice. Cursor sequence 1, 2, 1, 2. An informational leading gap is reported in the lower voice. |
| `python3 -B -m unittest -v` | 15 cases pass. Sixty three-region permutations preserve cursors 1,2,3,2,1,0,1,2,3. Crossing mutations stop with P1/m.1, child 7 (backup) and child 12 (forward), both naming the 3/2q boundary. |
| Upstream 03c | Actual source SHA-256 `9795a6ffef846fc5d38947f3123d9b635d098763600a7bf72e5f10f0ab2fed8d`. Reconstructed maps 0q=1, 2q=8 then 0q=8, 2q=38. Both bars 4q, no findings. |
| `python3 meterwalk.py fixtures/volkslied.mxl` | All 18 score rows retained, 0 errors and 4 boundary reviews. |

Optional reproduction of the external reference uses its public regression artifact. The upstream file is not bundled.

```sh
curl -fLsS https://lilypond.org/doc/v2.26/input/regression/musicxml/e5/lily-133f9224.xml -o /tmp/meterwalk-03c.xml
sha256sum /tmp/meterwalk-03c.xml
python3 meterwalk.py /tmp/meterwalk-03c.xml --timeline
```

Scope: timed partwise music with one part-wide meter. A combination of retroactively declared changes and sustained notes spanning multiple scale segments can leave both reconstructions unable to certify the cursor. In this case the command returns an input diagnostic. The official score checks establish compatibility with these files only.
