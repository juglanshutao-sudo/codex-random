# P14 折返行 · 独立基础系统终验

**通过。** 评审人 `/root/secondbench`，最终冻结提交 `ad929225ccf95530e5fcae984234409918e73001`，初审提交 `9cb47fe31a1161d9a0dfaeafe2361f9c0954f12e`。逐一核对最终 Git 树中本项目的 25 个文件。本机 Python 3.12.14、FriBidi 1.0.16、ICU 76.1，Unicode 数据 16.0.0。三条首审反例均已关闭。

## 原始反例

- 对无终止换行的 `A א  A` 与 `A א  אA` 分别用 `sheet.py inspect - --breaks 5 --save FILE --pick scalar:3` 导出，再运行 `sheet.py diff a.json b.json`。L3、L4 两条均写为 levels，明确显示段级 0→1、行级 0、行槽分别保留 0:3 / 0:4；对新增字符和真实位移仍分别标明 insert / move。
- 将第一张表中 `chars[0].line_level` 的 0 依次改为 false 和 0.0。分别运行 `sheet.py replay FILE` 均返回 2，带完整字段路径以及 bool / float 类型。初审保留的混合 CRLF/LS/隔离符档案可正常复开。其 UTF-16 单元 10 仍回到标量 9 的 🙂、行槽 1:4。
- 对 `abc א🙂 ב٣ x` 指定 ltr 与断点 4、8，独立调用 `Oracle().validate`。三行中两行严格相同。末行 ICU 原生层级 [0,0,0]，段级及独立 L1 结果均为 [2,0,0]，产品行级也为 [2,0,0]，视觉顺序 [8,9,10]，记为单向等价。向分类器另给错位的视觉表 [9,8,10] 与伪造的产品层级 [4,0,0]，分别得到 visual-order-mismatch 和 normative-level-mismatch。该例验证等价分类所放宽的边界。

## V3 混合行轨迹与回读

自行用实际 RLE/PDF 控制符生成 `A א⟨RLE⟩𞤀 12⟨PDF⟩ ב  ג`。以 `sheet.py inspect - --base ltr --breaks 11 --save mixed.json` 保存。用 `sheet.py trace mixed.json --pick QUERY` 分别经 scalar:4、byte:8、utf16:5、visual:0:7 选中同一阿德拉姆字符。源标量 3、8 经 X9 移除，字符位于初始槽 3。按打印区间独立重放每轮翻转，层级 2 翻转 [5,7)，层级 1 翻转 [2,9)，最终槽为 7。每轮的顺序均与输出相符，末序 [0,1,10,9,6,7,5,4,2] 与独立回读 JSON 的 visual_to_logical 完全相同。选择标量 3 可读到 X9 移除原因，越界行 99 返回 2。

另对自带 mixed.json 的第 0 行追踪 UTF-16 单元 5，显示行尾 L10 段级 1→行级 0，两次翻转后所选补充平面字符落到槽 7。全量执行 `python3 -B verify_corpus.py`，91,707 个字符案例与 770,241 个类/方向案例共 861,948 个，0 失败。全量执行 `python3 -B verify_icu.py`，27 行中 25 行严格相等，2 行属于已解释的单向等价。

这些结论适用于给定 UCD 的双向标量映射、段/行层级以及 L2 轨迹。实际字形塑形、组合符的绘制和像素光标仍需在排版引擎验证。[三项参照及首次归因](P14-practical.md)
