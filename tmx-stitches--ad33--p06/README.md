# 译段标签对针

接收供应商 TMX 后，运行一次命令即可按翻译单元检查每个目标语的排版代码。报告给出原译片段、可定位的标记路径和修复线索。适用于可信的本地 TMX 1.4/1.4b。运行需要 Python 3.9 或更高版本，仅使用标准库；本批在 Python 3.12.14 验证。

## 运行

在含 stitches.py 的目录运行。以下三条命令分别生成全语种报告、法语 CSV，以及附供应商约定的报告。

```sh
python -B stitches.py examples/parcel.tmx
python -B stitches.py examples/parcel.tmx --source en --target fr --format csv -o parcel-fr.csv
python -B stitches.py examples/lights.tmx --rules examples/fr-rules.json -o lights.jsonl
```

每个 TU 从 `tu.srclang` 或 `header.srclang` 取得源语，`--source` 优先。若头部声明 `*all*`，需明确指定源语。目标语默认取各 TU 实有的其余语种，重复传入 `--target fr --target de` 可指名检查并发现缺段。依据 `tuv` 上的 `xml:lang` 忽略大小写匹配，保留地区代码。缺少或重复的语言变体会保留诊断行。退出码 0 表示报告成功生成，包括发现问题的情况，2 表示输入、规则或输出失败。输出到文件时，全部读完后才替换目标。读取 stdout 的程序应同时检查退出码，解析在文件尾失败时可能已产生前面的行。

## 定位提示文本被移到正文的错误

运行下列命令可用编辑器核对原始 TMX。第一条仅看法语，第二条导出所有目标语，第三条在干净目录复算已保存的对照、位置和异常输出。

```sh
python -B stitches.py examples/tooltip.tmx --target fr --locations
python -B stitches.py examples/tooltip.tmx --locations --format csv -o tooltip.csv
python -B experiments/review.py
```

例中英文 `tooltip` 的 x=2 在 x=1 的提示文本子流内，法语将它放入了正文。报告给出 `subflow-change`。打开 [原件](examples/tooltip.tmx)，源侧代码从第 6 行第 52 列开始，目标侧从第 7 行第 52 列开始，对应原始字节偏移 282 和 376。同一 TU 的德语仅把整个提示挪到句首，结果通过。另一个 TU 将 x=9 从标签文字移入图标的子流，也会列入差异。父代码缺少 x 或有多个无法区分的同级 sub 时，按 `subflow-unresolved` 交给人工核对。[逐行前后对照](evidence/review/replay.json) · [带位置的 JSONL](evidence/review/v3-locations.jsonl) · [带位置的 CSV](evidence/review/v3-locations.csv)

启用 `--locations` 后，每行的 `unit_location`、`source_location`、`target_location` 对应 TU、原语 seg 和目标语 seg 的开始处；缺失语段的位置为空。代码清单和有路径的发现同时携带起点。行和列从 1 起算，列按 Unicode 码点计数，字节从 0 起算，包含文件头的 BOM。含标记的内部实体引用会额外标为 `entity_reference: true`，位置指向原件的实体引用。换行、编码或正文修改后应重新生成。编辑后可用相同命令复查。

## 如何据此回查

`unit` 是从 1 起算的 TU 序号，和可选的 `tuid` 一起定位原件。每个 TU 与目标语组合占一行。JSONL 原生保存列表，CSV 将列表放在 JSON 格式的单元格中。字段 `source_xml`、`target_xml` 保存了解析后重新序列化的 seg。两侧的 `*_codes` 给出原始属性、相对 seg 的路径，以及可唯一配对时的 `mate` 路径。

| status | 读法 | 实例 |
| --- | --- | --- |
| pass | 本次检查未发现差异 | dispatch-17 英→法，x 顺序互换且 i 重编 |
| defect | 存在段内结构或语种选择问题 | dispatch-17 英→德，目标 seg/bpt[2] 的 i=7 缺 ept |
| difference | 外部锚点、方向、明确的类型或数量有可核对差异 | lamp-31 英→法，孤立代码从 begin 改为 end |
| review | 缺少跨语身份、标识重复或存在暂无法解释的代码 | dispatch-18 两侧 ph 均无 x |
| accepted | 全部有证据的计数变化在约定范围内 | 法语可少一个 x=4 的灯图 |

行内保留全部 findings；一行有多类发现时，上表中 defect、difference、review、accepted 依次优先于 pass。段内问题有 `side` 和 `paths`。跨语计数有 `source_paths`、`target_paths` 及各侧数量。例外按目标语、标签、x、变化方向和单 TU 数量上限登记，it 还需要 pos。示例约定在 [fr-rules.json](examples/fr-rules.json)，它只放行灯图，对孤立标记的方向变化仍会出具差异。

## 检查原理与边界

- 按 TU 流式读取和释放 XML。每段按 i 验证 bpt/ept 的数量、先后关系和作用域。sub 与 hi 内的配对独立回查，整个 seg 的 bpt 号应唯一。合法交叉范围可按 i 正常闭合。
- 对唯一锚点的代码逐层比较 sub 的嵌套深度、所属代码和外部 x；在 ept 内嵌的 sub 由已闭合的 bpt 提供所属 x。兄弟代码及带标记的整个子流可随译序移动。纯文本子流缺少可追踪的内联代码时，正文语义与文本迁移仍需在编辑器中核对。
- 对已配对的 bpt 以及 ph、it、hi，比较标签、it 方向和 x 的多重集。重编 i、调整词序都允许。两侧代码均有明确 type 且相同身份计数一致时，另核对 type。十进制标识比较时忽略前导零，原始属性保留在报告中。
- 单个残缺的 bpt 优先报告其实际段内问题。同类无 x 代码可以解释对侧的已知锚点差异时，标记为待核。多个键共享同类无锚候选时，报告逐键列出可能性，未计算所有键共同可达的最小改动数。重复 x 本身列为待核，实际增减的数量独立报告。
- 输出适用于标记配对与数量交付检查。相同 x 不能证明原生代码内容或排版语义相同。未知内联元素列入待核。使用其他 TMX 版本、全 DTD 校验或自动写回原文时须另用相应工具。

## 验收与原始证据

```sh
python -B experiments/v0.py
python -B -m unittest discover -s tests -v
python -B stitches.py examples/parcel.tmx -o parcel.jsonl
python -B stitches.py examples/lights.tmx --rules examples/fr-rules.json -o lights.jsonl
```

[parcel.jsonl](evidence/parcel.jsonl) 依次得到 pass、defect、review、review。[lights.jsonl](evidence/lights.jsonl) 中灯图例外与 it 方向差异并存，第二条含 sub 内部的 bpt/ept，第三条报告 x=2 的重复和计数增加。[CSV](evidence/parcel.csv) 与 JSONL 可交叉回查。[测试记录](evidence/tests.txt) 包括换序、交叉范围、跨子流伪配对、重复、独立目标语、可选锚点、规则、CSV 转义及损坏输入的输出保护。

另对两份上游原件运行相同审计器。Maxprograms 的英语→西班牙语导出有 35 个 TU，均无内联代码。Heartsome 导入测试样本的英语（美国）→中文（中国）共 314 个 TU，含 773 个 bpt 和 773 个 ept，其中 199 个 TU 因无 x 待核。以下为可选联网复核命令，另可用 `--input 路径` 指向同一原件；脚本核验 SHA-256 并输出计数。保存结果见 [导出样本](evidence/upstream.json) 和 [导入样本](evidence/upstream-import.json)。

```sh
python -B experiments/upstream.py export
python -B experiments/upstream.py import
```

25 项当前测试的逐项结果见 [V3 测试](evidence/review/v3-tests.txt)。[V1 原始反例输出](evidence/review/v1-before.jsonl) 和 [V2 结构对照](evidence/review/v2-after.jsonl) 可独立核对。原独立评审的报告及 V1 原始演示保留作为历史基线。

## 依据与参照

- ETSI GS LIS 002 V1.4.2（2013-02）4.3.1 和 4.3.2 描述内联元素及 i、x、pos、xml:lang。尤其是 i 允许编码范围交叉，x 可跨语言换序匹配，ept 经由已配对 bpt 获得外部身份。[ETSI 规范](https://www.etsi.org/deliver/etsi_gs/lis/001_099/002/01.04.02_60/gs_lis002v010402p.pdf)
- Maxprograms TMXValidator 面向整个 TMX 规范与 DTD，2.6.0 专门加强了 i 与 x 检查。本项目聚焦可交付给供应商的逐语种证据表。[TMXValidator](https://maxprograms.com/products/tmxvalidator.html)
- OmegaT 的标签问题检查可供译者在编辑器内核对；本项目把标记路径连同两个片段导出，供批量回查。[OmegaT 使用手册](https://omegat.sourceforge.io/manual-standard/en/chapter.how.to.html)
- Okapi TMX Filter 面向过滤与转换，该过滤器的说明列明 sub 支持限制，本项目对 sub 内的配对保留定位。[Okapi TMX Filter](https://okapiframework.org/wiki/index.php/TMX_Filter)

## 许可证

原创源码、样本和文档按 [MIT 许可证](LICENSE) 提供。上游文档和两份公开语料由原权利人许可；项目仅保存来源、摘要值和运行计数。
