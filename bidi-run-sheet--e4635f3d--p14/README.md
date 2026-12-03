# 折返行 · Bidi Run Sheet

给排版与光标定位工程师的终端检查器。两段报价同时含有希伯来文、阿拉伯文、英文货号和数字。在第二段给阿拉伯文商品名加上 RLI…PDI 后，后面的 ASCII 数字 `1` 从第 4 行槽 0 移到槽 6，层级从 2 降到 0。两份示例文本、完整映射和差异记录均可逐字符复查。

## 运行

需要 Python 3.10+、可由动态链接器查到的 GNU FriBidi（Unicode 数据 **16.0.0**）。实测 Linux x86-64、Python 3.12.14、FriBidi 1.0.16。ICU 76.1 只用于独立核对。示例和两份官方一致性数据已随项目提供，可离线运行；运行目录为本项目根。

```sh
python3 sheet.py replay examples/after.json --pick utf16:18
python3 sheet.py diff examples/before.json examples/after.json
python3 sheet.py inspect examples/before.txt --base auto --breaks 7,15,28
```

第一条定位到 🙂 的第二个 UTF-16 单元。终端返回标量 17、UTF-8 字节区间 [26,30)、UTF-16 单元区间 [17,19)、第 2 行视觉槽 3。用 `--pick scalar:17`、`--pick byte:28` 或 `--pick visual:2:3` 可查到同一条记录。

## 对照自己的排版

1. 准备 UTF-8 文本，给出手动换行的标量边界和段落基方向 `auto`、`ltr` 或 `rtl`。文件名 `-` 读取标准输入。例子中的边界 7 表示在标量 7 **之前**换行。
2. 修改隔离范围后调整手动换行点，以保持同一处内容换行。下面的修订在第一段货号两侧插入 LRI、PDI，在第二段阿拉伯文两侧插入 RLI、PDI。两个文本均含实际 LF。
3. 导出两个 JSON，重放、比较行号、视觉槽与层级。重放会核对输入、引擎标识和每条推导记录；无效 UTF-8、断点越界、拆开 CRLF 或查询无效均返回退出码 2。检查通过后再原子替换目标文件。

```sh
python3 sheet.py inspect examples/before.txt --breaks 7,15,28 --save before-run.json
python3 sheet.py inspect examples/after.txt --breaks 8,17,30 --save after-run.json
python3 sheet.py replay after-run.json --pick visual:4:6
python3 sheet.py diff before-run.json after-run.json
```

直接阅读终端实录 [修改前](evidence/before.txt)、[修改后](evidence/after.txt)、[16 项逐字符变化](evidence/diff.txt)。在大量重复字符的不同文本间，diff 按逻辑序最长连续匹配块对齐。两套原始坐标可用各自的 replay 精确核验。

## 坐标与规则

| 字段 | 坐标约定 |
|---|---|
| `logical`, `start`, `end`, `breaks` | 全文件零基 Unicode 标量；区间左闭右开。每个组合符标记占独立位置。 |
| `utf8`, `utf16` | 全文件字节与 16 位单元区间；补充平面字符占两个 UTF-16 单元。中间偏移查询返回所属标量。 |
| `line`, `visual` | 自零开始数行；视觉槽在各行内从左数起。槽描述 UAX #9 L2 的标量顺序。 |
| `logical_to_visual` | 用全局逻辑位置减去行首索引查表。X9 删除的位置为 null。 |
| `visual_to_logical` | 用行内视觉槽查表，返回全局逻辑位置。 |
| `paragraph_level`, `line_level` | 前者是 FriBidi 的整段结果，已含 B/S 的部分 L1 处理；后者应用行级 L1 重置。段落本身的基准层级是 `paragraphs[].base_level`。 |
| `isolates` | 全段匹配 LRI、RLI、FSI 与 PDI，支持嵌套；`pdi=null` 表示直到段尾仍未闭合。`orphan_pdi` 列出单独出现的结束符。 |

程序先按 B 类分段，保留 CR、LF、CRLF、NEL 等全部源标量；CRLF 视为一个段终止序列。U+2028 在段内换行。段末换行保留末尾空行。先计算整段层级及配对括号，再按断点应用 L1 和 L2。L1 重置末尾空白和隔离控制符，L2 按级别从高到低反转连续区段。每行的标量标签直接打印为可审计的 ASCII，终端自己的 Bidi 规则不会二次重排这些标签。

X9 类（含 BN、显式嵌入/覆盖控制符和 PDF）保留源索引，视觉槽和层级为 null。隔离符、LRM、RLM、ALM 仍可占用算法槽，导出标记 `bidi_control`。行号、槽号用于算法核对。字形塑形、L3 组合符调整、L4 镜像、字素簇及像素光标由渲染系统决定。

## 实测与复验

```sh
python3 test_sheet.py
python3 verify_icu.py
python3 verify_corpus.py --quick
python3 verify_corpus.py
```

- 完整 Unicode 16.0.0 BidiCharacterTest 逐码点及 BidiTest 逐方向位共 **861,948** 个案例，层级与视觉次序全部匹配。BidiCharacterTest 同时检查段落基准层级。官方数据仅覆盖单行至 L2。压缩文件解压后的 SHA-256 随运行校验，原始散列和计数见[全量结果](evidence/conformance.json)。[官方 BidiCharacterTest](https://www.unicode.org/Public/16.0.0/ucd/BidiCharacterTest.txt) · [官方 BidiTest](https://www.unicode.org/Public/16.0.0/ucd/BidiTest.txt) · [数据许可](data/UNICODE-LICENSE.txt)
- 另一条实现调用 ICU 的 `ubidi_setPara`、`ubidi_setLine`、`ubidi_getLevels` 和 `ubidi_getVisualMap`。六组真实字符输入共 15 行，逐条核对层级和视觉顺序，含代理对、组合符、嵌套隔离、X9、换行截断的空格。对照程序显式物化 L1 后的级别数组。ICU 76.1 在 “A אב  ג! B” 的断点 6 直接取 visual map 时会交换两个行尾空格，先取 levels 后顺序为 4、5。[版本与逐例计数](evidence/icu.json)
- 7 组回归覆盖硬换行、从整段继承数字方向、反向查询、隔离失配、控制符、原子输出及错误后重试。终端示例的第二个段落在相同断点下展示隔离外数字降级和视觉移动。

## 三项参照与边界

| 参照 | 参照的具体能力 | 本项目的取舍 |
|---|---|---|
| [UAX #9 修订 50](https://www.unicode.org/reports/tr9/tr9-50.html) | BD9 跨隔离嵌套匹配 PDI，L1 定义行尾重置，L2 定义按级翻转。 | 整段解析复用 FriBidi，行级规则和双向表在 Python 中实现；输出可核查标量轨迹。 |
| [ICU Bidirectional Algorithm](https://unicode-org.github.io/icu/userguide/transforms/bidi.html) 与 [ICU 76.1 API](https://github.com/unicode-org/icu/blob/release-76-1/icu4c/source/common/unicode/ubidi.h) | 同一个段落对象可分出多行；原生索引与级别使用 UTF-16。 | 产品输出标量、字节、UTF-16 三套坐标，用 ICU 单独比较行级结果。 |
| [FriBidi 1.0.16](https://github.com/fribidi/fribidi/blob/v1.0.16/lib/fribidi.h) | `fribidi_log2vis` 为单行段落同时给出逻辑、视觉索引；低层接口可整段解析并包含括号信息。 | 调用 `fribidi_get_par_embedding_levels_ex` 复用整段算法，通过独立 L1/L2 实现按多处断行的检查。 |

## 阶段与参与

- **V0** 检验行内末尾空格和段落层级能否分离。在 “A אב  ג! B” 标量 6 前换行，逻辑 4、5 的段级均为 1，行级均为 0。行首 6 个视觉索引为 0、1、3、2、4、5；`test_line_l1_differs_from_paragraph` 可复验。仅靠单行官方数据无法覆盖这项断行行为。
- **V1** 完成 UTF-8 文件/stdin、逐行两套映射、四类坐标查询、隔离匹配、两份 JSON 的重放比较及离线验证。上列全量官方数据、ICU 多行样本、CLI 正常及恢复路径均已执行。缺口是仅凭行级别及结果仍须手工还原每一层的 L2 翻转。
- 本批次 P14 实作与实测由 Codex 项目负责人完成，批次统筹为 Codex 主智能体。Unicode Consortium、ICU 和 FriBidi 为规范、数据与参考实现来源。
