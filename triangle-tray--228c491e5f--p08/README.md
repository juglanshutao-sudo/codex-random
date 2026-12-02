# 三杯盲评 · Triangle Tray

更换饮品原料后，能品出两批饮品有差异吗？由协调人分配样品、厨房按盲码摆盘、每位评审仅交一次选择。封存回收单后，程序给出可手算复核的单侧精确概率。全程离线，数据保存在本机。负责人为批次 20261201-228c491e5f 的 P08 负责人。

**先看一场演练。** 这场合成演练应邀 16 人，交回 14 张纸卡。12 人有效作答，1 张双勾、1 张空白，另有 1 人缺席、1 张卡未回。8 人答对，单侧概率为 3323/177147，约 0.01876，达到预登记的 0.05 门槛。[一张独立盲卡](evidence/v3-session/print/panel/CA202983B5-001.html) · [厨房备样单](evidence/v3-session/print/staff/preparation.html) · [可裁杯签](evidence/v3-session/print/staff/cup-labels.html) · [封存报告](evidence/v3-session/report.txt)

## 运行演练

使用带 SQLite 的 Python 3.9 或以上版本。准备和统计仅依赖标准库。打印件用支持 CSS 分页的桌面浏览器打开。以下命令从项目目录运行，目标目录须为新路径。

~~~sh
python3 examples/demo.py citrus-demo
python3 examples/demo.py citrus-seven --correct 7
python3 -m unittest discover -s tests -v
~~~

两份演练各自生成新盲码。第二份有 7 人答对，同样 12 份有效回答，单侧概率为 11771/177147，约 0.06645，本场证据不足。示例脚本会读取厨房键来构造已知答案，适用于合成演练。

## 办一场盲评

1. 确定两批材料、人数和 α，再准备场次。每份卡只分配给一位此前未参加本场的独立评审。卡号含本场随机标识，无需将评审姓名留在数据库。
2. 输出打印目录。厨房使用 `staff/preparation.html` 按盘号从左到右放杯，每张备样纸页首有场次、工作人员标记和 A/B 原料键。打印同目录内的 `cup-labels.html`，沿虚线剪开后每杯贴一签。单张杯签保留卡号、杯位与三位码；每张 A4 最多容纳 9 盘。实际样品使用相同容器、同量与同温度。复核盘号和卡号一致。把 `panel/all-cards.html` 用 A4、100%、关闭页眉页脚、单面打印，每页至多两张可裁开的卡。单人补打使用 `panel/<卡号>.html`。
3. 只将评审本人的三杯与对应卡交给该评审。作答时独立勾选其中一个盲码。厨房键、完整场次数据库和工作人员归档均包含答案，仅交给工作人员。
4. 将 `print-pack/staff/responses-template.csv` 复制为 `answers.csv`。按纸卡填入 `choice`，每张卡占一行。到场并作答填三位码，确认缺席填大写 `ABSENT`，未收回留空或省略该行。已收到的双勾或空白纸卡在 `status` 填 `INVALID`，在 `reason` 记入作废原因，`choice` 如实转录纸面原始标记（空白原件留空）。例如 `卡号,317/646,INVALID,双勾`。正常作答、缺席和未回都将后两列留空。旧式 `card,choice` 文件仍可直接收卷。一人收到多张卡、评审间交换答案、重复测量等情况会改变独立性，需要重新审查研究设计。
5. 用 `check` 查重与核对错盘、未知卡、缺席和未收回。每次输入都是当时全体答卷的完整快照。封存前在原 CSV 更正转录，重复核对。确认选择后封存。若仍有未收回卡，核对显示的卡号后添加 `--accept-missing`。同一场次无法通过 CLI 二次封存。
6. 读取报告，导出工作人员 ZIP；内含实际接收 CSV 原始字节、全部已冻结盘位与纸卡、带逐人答对、答错、作废原因和原始勾选、缺席、未回记录的台账和汇总报告。原输入摘要可用于交接时核对文件。SQLite 需要本地可写文件系统。纸卡和原始交卷的线下保管由工作人员负责。

~~~sh
python3 tray.py prepare tasting.db --a '旧批次 L17' --b '新批次 L18' --people 14 --alpha 0.05
python3 tray.py print tasting.db print-pack
cp print-pack/staff/responses-template.csv answers.csv
# 根据已收回纸卡编辑 answers.csv，然后执行
python3 tray.py check tasting.db answers.csv
python3 tray.py seal tasting.db answers.csv --accept-missing
python3 tray.py report tasting.db
python3 tray.py report tasting.db --json
python3 tray.py archive tasting.db staff-only.zip
~~~

重打时以原数据库运行 `print`，选择新的输出目录。三个杯位的盲码、摆样键、卡号与原件逐字节一致。重新执行 `prepare` 创建另一场，会分配新盲码。请将场次文件放在工作人员专用目录。

## 方法与解释

- 两种样品在每盘构成一奇两同。AAB、ABA、BAA、BBA、BAB、ABB 六种呈样顺序各获相同基础数量，余数从六种顺序无放回抽取，再将所有盘打乱。对任意 1–300 人，两种顺序的分配数最多差一。余数情况下未保证每种奇杯位置的人数完全相等。
- 从 100–999 中无放回抽取每杯的三位码，与样品身份和具体顺序分别随机化，全场码唯一。300 人上限来自 900 个盲码。数据库保留一次分配，重印无需重跑随机过程。
- 在零假设下，每位独立评审机会答对率为 1/3。给定有效人数 n、答对数 k，求和 P(X ≥ k) = Σ C(n,j)·2^(n−j) / 3^n，j 从 k 到 n。使用整数及有理数，按 p ≤ 预登记 α 决策。临界数是能达到门槛的最小答对数。
- 已回无效、确认缺席和未收回分列。交回张数等于有效加已回无效；统计分母 n 只含有效作答。零份有效答案只封存回收情况，p 值和门槛为空。人数过小时可能即使全对也无法达到给定 α。若缺答取决于难辨程度，结果的代表性会受影响。
- 达到门槛支持本场存在可感知的样品差异，差异具体属性、大小和偏好需另行测量。未达门槛只表示本场证据不足。重复打分、组内依赖、可选停止及正式等效性检验超出这里的计算设计。

## 需求与三个参照

| 公开资料（2026-12-01 查阅） | 在本项目中的核对与现有边界 |
| --- | --- |
| [澳大利亚葡萄酒研究所 AWRI · Triangle](https://www.awri.com.au/industry_support/winemaking_resources/sensory_assessment/sensory-difference-methods/triangle/) | 纸面操作表列六种摆样方法，以及 5 人中 4 人答对的实例。V0 枚举全部顺序，独立核得此例 11/243。其重复品评场景需要另外建模。 |
| [Compusense · Single Triangle Test Setup](https://support.compusense.com/portal/en/kb/articles/single-triangle-test-setup) | 文档明确每次让评审从三样中选择一个异样。本项目为同一流程生成独立单问题纸卡与私有制备键。仅查看公开操作页，未登录或执行商业软件。 |
| [sensR · 方法参考手册](https://cran.r-project.org/web/packages/sensR/refman/sensR.html) | 区分辨别检验、功效、样本量与感官模型。本项目聚焦单次独立差异检验，核对精确机会分布；样本量设计、d′ 与相似性推断不在范围内。未安装运行 sensR。 |

这些方法和纸表说明制样、收答、计数是实际存在的岗位任务。通过同一套离线场次减少错配、错发能改善多少，仍需现场试用。这里的可重跑证据全部使用合成答案，未收集实际试饮结果或真实用户评价。

## 源码与证据

`method.py` 负责随机化及精确检验，`session.py` 负责 SQLite 场次、CSV 点收与封存，`paper.py` 负责角色分开的纸件与归档，`tray.py` 是命令入口。`examples/demo.py` 驱动实际 CLI，`tests/` 覆盖方法和全流程。[阶段与复现记录](evidence/stages.md)

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
