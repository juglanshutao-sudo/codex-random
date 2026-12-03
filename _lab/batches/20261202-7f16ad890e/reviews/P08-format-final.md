# P08 · 独立终审

通过。评审人 /root/formats 以冻结提交 52b7dc2a26a297cc66622f713dcd7bd7cba30e2c 的 P08 逐 blob 副本，实测 GDEF VariationIndex 与 HarfBuzz 实例查询。

- 重取 V1 反例（静态 Noto Sans，GDEF 1.2，f_f_i 第二光标的 VariationIndex 为 4/17），执行 `python caret_folio.py dangling-var.ttf --glyph f_f_i --findings-only --format json -o case.json`。新进程重开 JSON 得该行、invalid-variation-reference、missing-store，并保留 4/17。原先被筛去的错误引用在此版本保留。另运行 `python -B evidence/verify_variations.py` 检查真实二进制的内外越界、有效条目和双 65535 的合法哨兵。
- 以 AxisProof.ttf 跑 `python caret_folio.py samples/AxisProof.ttf --glyph fi --harfbuzz ltr --axis wght=值 --format json -o case.json`。用独立的 fontTools.varLib.instancer.instantiateVariableFont 生成每个权重的静态实例，读取实际 GDEF LigCaretList 中的 Coordinate。100、400、450、525、650、775、900 分别返回 300、300、312、330、360、370、380 设计单位，与每份 HarfBuzz JSON 相同。450、525、775 另外覆盖非线性映射的两个区间。
- 哈尔夫巴兹 10.2.0 在真实 Noto Sans LTR 的 f_f_i 返回 [315,631]，Noto Sans Arabic RTL 的 uniFDF2 返回 [-322,0,963] 并保留直接组件数分歧。`python -B evidence/verify.py` 和 `python -B evidence/verify_runtime.py` 通过，覆盖集合成员、竖排、F2/F3、JSON 重开和失败时保留先前输出。另传 wght=-inf 得退出 2 并列出 100..900 轴范围。证据范围为字体原点的未排版光标，应用中的实际选区另行测量。[HarfBuzz 布局 API](https://harfbuzz.github.io/harfbuzz-hb-ot-layout.html#hb-ot-layout-get-ligature-carets)
