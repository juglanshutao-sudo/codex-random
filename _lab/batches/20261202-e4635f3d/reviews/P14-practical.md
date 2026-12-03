# P14 折返行 · 首轮独立实用与基础系统评审

评审人 `/root/secondbench`，冻结提交 `9cb47fe31a1161d9a0dfaeafe2361f9c0954f12e`。按 Git 树核对 `bidi-run-sheet--e4635f3d--p14` 的 20 个文件，在独立临时目录以 Python 3.12.14、GNU FriBidi 1.0.16、ICU 76.1、Unicode 16.0 执行。结论为行映射与官方单行集合通过。diff 的诊断展示、复开校验和 ICU 跨实现解释需要修复或补足。

## 文本 → 映射 → 查询 → 修改 → 复开

自行构造文本 `x ⟨RLI⟩א(ع١)⟨PDI⟩🙂⟨CRLF⟩Z⟨PDI⟩⟨LS⟩عِ`，尖括号名称在 UTF-8 文件中分别是实际控制字符。经标准输入运行 `sheet.py inspect - --breaks 5 --save a.json --pick scalar:8`，得到 17 个标量、2 段、4 行。RLI 从 2 配对到 8，第二段标量 13 的 PDI 被识别为孤立。逐行枚举视觉数组的所有索引，均可由逻辑数组反查。对同一文件分别运行下列四种查询。

```sh
python3 -B sheet.py replay a.json --pick scalar:9
python3 -B sheet.py replay a.json --pick byte:18
python3 -B sheet.py replay a.json --pick utf16:10
python3 -B sheet.py replay a.json --pick visual:1:4
```

四条均回到 🙂，UTF-8 区间 [16,20)、UTF-16 区间 [9,11)、第 1 行槽 4。将基方向改为 rtl，另存 b.json 后 `sheet.py diff a.json b.json` 完成并给出 17 项变化。在同一输出路径先提交拆开 CRLF 的断点 11，再提交单字节 FF，两次退出 2，旧输出的 SHA-256 均保持一致。复开层级被改为 99 的人工损坏副本也退出 2。

独立重跑 `python3 -B verify_corpus.py`，BidiCharacterTest 91,707、BidiTest 770,241，共 861,948 个方向用例，两个集合均 0 失败；`python3 -B verify_icu.py` 自带 6 组 15 行成功。官方集合校验的是整段单行至 L2，它不能替代真实文件断行与复开操作。[Unicode 16.0 BidiCharacterTest](https://www.unicode.org/Public/16.0.0/ucd/BidiCharacterTest.txt) · [BidiTest](https://www.unicode.org/Public/16.0.0/ucd/BidiTest.txt)

## 可复现的问题与验收条件

1. **段级变化在 diff 中不可见。** 建两个无末尾换行的 UTF-8 文件，分别写入 `A א  A` 和 `A א  אA`，每个希伯来字符后首处有两个空格。对两份执行 `sheet.py inspect FILE --breaks 5 --save MAP --pick scalar:3`，首份段级/行级为 0→0，次份为 1→0。运行 `sheet.py diff FIRST SECOND`，标量 3、4 被各标一条 move，却分别打印为 `L3:SP at 0:3 level 0 -> L3:SP at 0:3 level 0` 和完全相同的 L4 两端。读者看不到真正的变化。验收要求显示段落级别由 0 到 1、行级仍为 0、槽未动；常规例子的实际位移仍能定位。
2. **布尔值冒充数值的损坏文件被判为完整。** 在 a.json 副本仅把 `chars[0].line_level` 从 JSON 数字 0 改成布尔 false。运行 `sheet.py replay wrongtype.json --pick scalar:0`，退出 0 并打印 REPLAY OK。Python 对这两个值判等，其他读取方可按不同类型处理它们。验收要求对得出的地图按字段及类型核对，合法交叉坐标通过，改成 false 的数值字段被拒并指出有问题的记录或字段。
3. **ICU 的行级压平会使扩展验证报假差异。** 自选 5 组含希伯来文、阿拉伯文、数字、补充字符、隔离符的多行样本送入 `verify_icu.Oracle().validate`，4 组正常；`validate("mixed", "abc א🙂 ב٣ x", "ltr", [4,8])` 报 logical 8 层级不符。独立直接读取 ICU 原生段数组确认 U+0663 的段级为 2。截为末行“٣ x”后，ICU 行数组为 [0,0,0]；产品为 [2,0,0]，两者视觉索引同为 [8,9,10]。AN 不属 L1 重置类别，产品保留 2 合理。ICU 源码对各级同奇偶的行使用单向优化。验收要求明确记录这个例子，在验证读数中区分视觉映射失败、等价优化级别、真正的规范级别差异，并为此样例独立断言段级与行级的依据。若仅声称原 6 组逐项一致，也需说明这类同视序差异的适用边界。[ICU 76.1 ubidiln.cpp](https://github.com/unicode-org/icu/blob/release-76-1/icu4c/source/common/ubidiln.cpp)

## 三个参照与质量边界

- UAX #9 规定整段解析、隔离配对、逐行 L1 重置和 L2 逆转的边界。产品能将源字符保留在逻辑坐标中，X9 删除项的视觉槽为空。此次仅验证算法标量槽；字形塑形、组合符在渲染器中的最终位置和像素光标属于另一个层面。[Unicode 16.0 发布说明](https://www.unicode.org/versions/Unicode16.0.0/) · [UAX #9](https://www.unicode.org/reports/tr9/)
- ICU 提供 setPara/setLine、级别与 UTF-16 视觉索引，适合独立检查。产品额外提供字节、标量、UTF-16 和行内槽的交叉查找，重放依赖一致的引擎版本。原生行对象的等价级别优化影响对照结果，见前述直接读数。[ICU Bidirectional Algorithm](https://unicode-org.github.io/icu/userguide/transforms/bidi.html) · [ICU 76.1 API](https://github.com/unicode-org/icu/blob/release-76-1/icu4c/source/common/unicode/ubidi.h)
- FriBidi 的 `fribidi_log2vis` 对单个段落输出双向索引和层级。产品使用其段解析，再自行处理每一行；真实使用收益体现于同一字符的四类坐标以及修改前后的可重开差异。终端差异漏掉段级，会直接妨碍排版工程师定位换行后看似仍在原位的字符。[FriBidi 1.0.16 公共头文件](https://github.com/fribidi/fribidi/blob/v1.0.16/lib/fribidi.h)
