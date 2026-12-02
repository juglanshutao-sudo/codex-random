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
