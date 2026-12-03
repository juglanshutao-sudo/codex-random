# 20261202-427db095 · 交付报告

16 项均完成 V0 至 V3，重要评审意见均已独立复验。探索项目 4 项，具有公开需求依据的项目 6 项。

[作品展示与逐项运行命令](gallery.md) · [作者、评审与提交](versions.md) · [全仓索引](../../catalog/README.md) · [批次复跑原始记录](verification.json)

| 槽位 | 作品 | 已测结果 | 核查 |
|---|---|---|---|
| P01 | [晶格和的截断账](../../../ewald-split--427db095--p01/README.md) | 比较 900 种配置。预算 300、容差 10⁻⁸ 时，推荐配置的截断上界为 3.4451×10⁻⁹。最大误差抵消为 9.9341 倍，低于预设十倍。 | [证据](../../../ewald-split--427db095--p01/evidence/audit.txt) · [终审](../../../ewald-split--427db095--p01/reviews/README.md) |
| P02 | [差一格的空圆](../../../incircle-filter--427db095--p02/README.md) | 局部翻边可逐步查看。513 个相邻浮点位置上，普通法误判 4 次，过滤法与解析圆判定全部一致。 | [证据](../../../incircle-filter--427db095--p02/evidence/demo-v3.json) · [终审](../../../incircle-filter--427db095--p02/reviews/README.md) |
| P03 | [过期队长与二选一](../../../stale-supermarket--427db095--p03/README.md) | 负载 0.8 的单件到达模型中，刷新周期从 8 增至 32 后，旧快照二选一从优于随机分派变为劣于随机分派。 | [证据](../../../stale-supermarket--427db095--p03/evidence/RESULTS.md) · [终审](../../../stale-supermarket--427db095--p03/reviews/README.md) |
| P04 | [恒温采样偏向哪一维](../../../thermostat-moments--427db095--p04/README.md) | 用 1,536 条独立链验证抽样误差。在 γ=2、hω=1.99 时，512 帧的位置平方和动量平方分别相当于约 509 个与 11 个独立观测。 | [证据](../../../thermostat-moments--427db095--p04/evidence/scan.txt) · [终审](../../../thermostat-moments--427db095--p04/reviews/README.md) |
| P05 | [线盘余量簿](../../../spool-burn--427db095--p05/README.md) | 真实 70 层切片预计用料 11.133443 g。输入两次称量的误差范围，可追到最早可能或必定缺料的源行。 | [证据](../../../spool-burn--427db095--p05/evidence/v3-weighing.txt) · [终审](../../../spool-burn--427db095--p05/reviews/workflow-final.md) |
| P06 | [拉伸边线校样](../../../ninepatch-proof--427db095--p06/README.md) | 真实 AOSP 按钮的伸缩切点和内距与 AAPT2 编译产物吻合；127 分区可编译，128 和 169 分区被拒绝。 | [证据](../../../ninepatch-proof--427db095--p06/evidence/compiler-plate.png) · [终审](../../../ninepatch-proof--427db095--p06/reviews/workflow-final.md) |
| P07 | [词形落点表](../../../surface-span--427db095--p07/README.md) | 逐词给出字符、UTF-8 字节与源行。两份固定树库共 773 句复核，447 个显式空白逐一追溯。 | [证据](../../../surface-span--427db095--p07/evidence/french-table.txt) · [终审](../../../surface-span--427db095--p07/reviews/workflow-final.md) |
| P08 | [分信规则试排](../../../mail-rule-rehearsal--427db095--p08/README.md) | 逐封比较两份 Sieve 规则，定位规则行和邮件原行。60 个编码对照样本全部符合预期。 | [证据](../../../mail-rule-rehearsal--427db095--p08/evidence/v3-repeat.txt) · [终审](../../../mail-rule-rehearsal--427db095--p08/reviews/workflow-final.md) |
| P09 | [潮退后的环衬](../../../tide-endpapers--427db095--p09/README.md) | 从可编辑水拓配方重印两张 A4。裁切区域与相应 PNG 逐像素一致，出血 3 mm，校准尺 50 mm。 | [证据](../../../tide-endpapers--427db095--p09/demo/desktop.jpg) · [终审](../../../tide-endpapers--427db095--p09/reviews/product-final.md) |
| P10 | [需量时段复算](../../../demand-blocks--427db095--p10/README.md) | 从商业楼区间电量复算需量。六月 1,440 个半小时窗口完整，峰值 6,064.54 kW；一月缺一个窗口，核账报告指出覆盖不足。 | [证据](../../../demand-blocks--427db095--p10/evidence/v3-offline.json) · [终审](../../../demand-blocks--427db095--p10/reviews/product-final.md) |
| P11 | [夹板里的雪](../../../clamp-indigo-atlas--427db095--p11/README.md) | 五页作品册、A4 夹板和九张布样。折层与布面可双向定位，47,104 个像素通过独立翻转对照。 | [证据](../../../clamp-indigo-atlas--427db095--p11/edition/folio.pdf) · [终审](../../../clamp-indigo-atlas--427db095--p11/reviews/product-final.md) |
| P12 | [定位板纸样](../../../switchplate-paper--427db095--p12/README.md) | 四页拼版上一枚旋转 30° 的孔，242 个几何采样位置全部吻合。人为错移第 4 页 1 mm 后，该页命中从 108 降至 1。 | [证据](../../../switchplate-paper--427db095--p12/demo-seams/proof.pdf) · [终审](../../../switchplate-paper--427db095--p12/reviews/product-final.md) |
| P13 | [质数信使](../../../fraction-courier--427db095--p13/README.md) | 双计数器程序编成分数表，可重放、定位首个分歧，还能为入口走不到的相位构造整数反例。 | [证据](../../../fraction-courier--427db095--p13/evidence/transfer.jsonl) · [终审](../../../fraction-courier--427db095--p13/reviews/product-final.md) |
| P14 | [半步枝园](../../../dyadic-grove--427db095--p14/README.md) | 限料题有 4 边和 5 边两种精确零局。可自行造题、保存，再任选先手对弈。 | [证据](../../../dyadic-grove--427db095--p14/evidence/puzzle-v3.txt) · [终审](../../../dyadic-grove--427db095--p14/reviews/systems-final.md) |
| P15 | [陪集排字台](../../../coset-press--427db095--p15/README.md) | 从群呈示生成陪集表，追查合并所依赖的原始定义与逆向箭头。四份归档的 66 次合并均有证据。 | [证据](../../../coset-press--427db095--p15/evidence/walkthrough.txt) · [终审](../../../coset-press--427db095--p15/reviews/systems-final.md) |
| P16 | [等候写回](../../../tagged-broadcast--427db095--p16/README.md) | 重开指定周期，核对寄存器与结果总线。故意对调广播时戳后，审计器定位到第 4 拍的仲裁错误。 | [证据](../../../tagged-broadcast--427db095--p16/evidence/same-register.json) · [终审](../../../tagged-broadcast--427db095--p16/reviews/systems-final.md) |

## 团队与配额

16 名项目负责人各负责一个槽位；含主智能体的实际并发上限为 7。P01–P04 各有三名独立评审，分别负责文献、方法与复现。P05–P16 各有一名独立评审实操、提出问题并复验。24 个项目级独立评审任务由 6 名评审承担，专项选题、设计研究与整合另计。

六项需求工作覆盖余料估算、Android 资源交接、树库标注、邮件规则演练、电表核账及键盘制板纸样。各项目说明保留具体公开工作流、参照、样本和适用边界。四项研究的假设、基线、阴性结果与原始数据见 P01–P04。

## 保存与复现

规范登记提交 [ef85938d](https://github.com/juglanshutao-sudo/codex-random/commit/ef85938d85c2b9fccd3386838b4ea1807bcfb0bf)，登记序号 1301–1316。工作分支 lab/20261202-427db095。批次验证脚本从 Git 修订逐项提取干净源码，所需环境见各项目 README。

    python -B _lab/batches/20261202-427db095/check_release.py 46a96c78 --browser --out replay.json

## 验证范围

印刷品检查了数字输出、像素和版面尺寸，未实体彩印、染布或开板。余料按输入材料参数估算，未实机打印称量。Android 校样经实际编译器核对，未验证手机实机显示。邮件工具实测范围为本地规则子集。实验结论仅覆盖声明的模型与参数。

[环境及登记经过](session.md) · [立项与备选比较](candidates.json)

## 远端回执

已在 [main 交付提交](https://github.com/juglanshutao-sudo/codex-random/commit/b9d27fd108ad07817136fd8b5abdb9eee112a110) 回读 16 份 V3 项目元数据，并在该修订核对各目录文件树、演示、审查及总索引。整合基线有 1,663 项，生成后共 1,679 项。所有 16 个题目的完成状态及对应 Git 树已写回[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/d4bb87127ad18a2911a178737b73fd7e62d3057b/registry/20261202-427db095)。

完整候选源码为 [46a96c78](https://github.com/juglanshutao-sudo/codex-random/commit/46a96c784edf4654e691f8911cd9fce6d61c7ec9)，逐项目、逐阶段的受审版本见版本表。干净源码复跑的 21 个命令均返回 0。交付检查核对 579 个项目文件及项目 README 中 226 处本地链接，并修正了固定版 Pillow 所需的 Python 版本说明。
