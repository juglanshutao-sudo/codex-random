# P08 · OpenType 连字光标独立评审（V1）

评审人 /root/formats，2026-12-02。对象为冻结提交 2e758317c1f91c90c5b6bc3bf11eb14646309af7 中 P08 的逐 blob 副本。真实字体的光标定位、组件追溯与保存重开通过。格式 3 悬空 VariationIndex 在报告中被列为 aligned，需要补明引用状态。

- `python evidence/probe.py` 独立 TTX 展开确认 Noto Sans 的 f_f_i，GID 1969、coverage 3，lookup 38 对应 f+f+i。另用 ctypes 调系统 HarfBuzz 10.2.0 的 hb_ot_layout_get_ligature_carets，默认 face、方向 LTR、字体缩放 1000 units/em，实际返回 2 个光标 [315,631]，与 CLI 一致。[HarfBuzz 布局 API](https://harfbuzz.github.io/harfbuzz-hb-ot-layout.html#hb-ot-layout-get-ligature-carets)
- `python evidence/verify.py` 全部通过，覆盖第二成员 TTC、错成员、错 glyph、无表、F2 轮廓点和越界点、F3 Device/VariationIndex、扩展 7→4。亲自运行 `python caret_folio.py samples/NotoSansArabic-Regular.ttf --glyph uniFDF2 --format json -o case.json`，重开与 evidence/arabic.json 作对象比较，一致。三个来源有两种不同的直接边界数 3、4，报告保留歧义。
- **错误引用在重点检查中消失**。在本项目的静态 NotoSans-Regular.ttf 上保留 f_f_i 的 F1=315，将第二个 caret 改为 F3、基础值 631，DeviceTable.DeltaFormat 取 0x8000、StartSize=4、EndSize=17。保存后二进制的 GDEF 为 0x10002，没有 VarStore。分别用 `python caret_folio.py derived.ttf --glyph f_f_i`、`--format json -o case.json` 与 `--findings-only` 检查。文本标签为 aligned；重开 JSON 得 variation-index 4/17、findings=[]；筛选版显示 shown 0。这是能够静态断定的悬空引用。规范将这些调整量存于 GDEF 的 ItemVariationStore，1.3 版才有相应入口。[OpenType GDEF](https://learn.microsoft.com/en-us/typography/opentype/spec/gdef)
- 位置在 caret_folio.py 的 read_caret（第 45 行起）与 classify（第 76 行起）。建议在保存原始索引同时，区分无存储、外索引越界、内索引越界、有效引用，以及规范允许的无变化哨兵，令失效项出现在 findings-only。作者 V1 的 F3 检查只断言两个索引被转录，验证引用存在性仍需覆盖。此建议无需计算任意实例的实际调整量。
