# Gesture Folio · 单笔手势词表

给开发手写笔、触屏或其他定位设备交互的人。把设备记录的一笔坐标交给 CLI，在本地训练一份可重开的词表。每次识别都返回类别排名、相似的训练笔迹、类内距离上限和第二候选的差距。陌生笔划进入待核队列，开发者可以回看原轨迹、补标签、重训并保留旧模型作对照。

## 先看一笔

运行环境为 Python 3.10+，仅需标准库。本次验证使用 Linux、CPython 3.12.14 和 SQLite。以下命令均从项目目录执行。

```sh
python -B folio.py predict examples/model.json examples/turn.json
demo_dir=$(mktemp -d)
python -B demo.py "$demo_dir"
python -B folio.py inspect "$demo_dir/gestures.db" 2
python -B -m unittest -v
```

第一条命令应返回 `accept` 和 `turn`。演示目录保留 SQLite 笔迹库、初始模型和纠错模型。一笔较宽的拐弯最初与最近样本相距 0.2028，超出 0.0450 的类内上限。演示把它标为 `turn`，同时把另一笔来回折返标为词表外。重训后，另一条从未加入训练的宽拐弯由待核变为接受，距离降至 0.0186；折返仍待核。可核对[完整输出](evidence/demo.json)。

## 用自己的词表

```sh
work=$(mktemp -d)
python -B folio.py import "$work/folio.db" examples/training.json
python -B folio.py train "$work/folio.db" "$work/v1.json"
python -B folio.py predict "$work/v1.json" examples/wide-turn.json --log "$work/folio.db" --writer d
python -B folio.py predict "$work/v1.json" examples/foldback.json --log "$work/folio.db" --writer d
python -B folio.py review "$work/folio.db"
python -B folio.py inspect "$work/folio.db" 1
python -B folio.py resolve "$work/folio.db" 1 --label turn
python -B folio.py resolve "$work/folio.db" 2 --unknown
python -B folio.py train "$work/folio.db" "$work/v2.json"
python -B folio.py predict "$work/v2.json" examples/new-wide-turn.json
python -B folio.py review "$work/folio.db" --all
```

* **输入协议。** 导入 JSON 数组，每条含唯一字符串 `id`、`label`、可选 `writer` 和 `points`。每条轨迹是同一落笔到抬笔间按时间排序的 `[[x,y], ...]`，2–50,000 点，屏幕坐标向右、向下为正，坐标值的绝对值最多 10¹²。连续重复点可接受，完全静止的笔划返回输入错误。训练至少需要两个标签，每类至少两笔。可直接修改[原创训练样本](examples/training.json)，也可把设备导出的 JSON 管道传给 `import DB -` 或 `predict MODEL -`。
* **待核和纠错。** 使用 `--log DB` 时会保存所有判断和原始输入。默认队列只列出尚未处置的待核笔划；`--all` 同时显示已接受的判断，方便纠正误接受。按实际输出的事件号操作。检查命令把起终点轨迹图写到标准错误，把原始坐标、模型指纹和全部类别证据写到标准输出。S 和 E 表示首尾，@ 表示首尾落在同一格。`resolve --label` 新增一个训练样本，`--unknown` 记录词表外处置。建立新类别时须补足两笔再训练。
* **保存和重试。** 新模型写入单独 JSON 文件，可以复制到只做识别的离线机器。训练完成后显式选择新文件，事件继续关联作出原判断时的指纹。同一批相同 ID 和内容可重复导入，ID 冲突会回滚全批。相同处置可重试，冲突处置会被拒绝。相同路径的两次 `predict --log` 各记一条真实事件。数据库保留原坐标，模型包含归一化样本，按本地笔迹资料管理这两个文件。
* **判断契约。** 用 `decision` 和 `label` 驱动上层逻辑。待核时 `label` 为空，`ranking[0]` 仅供排查。距离与阈值同为归一化坐标下的 RMS。返回的 `margin` = (第二距离 − 第一距离) / 第二距离，是相对间隔，没有概率意义。识别器只提出标签。设备采集、业务命令执行以及应用内的辅助控制由调用方提供。离线工作流无账户、网络调用或按次费用。

## 模型怎样学

相邻重复点先合并。把最长包围盒边统一缩放到 1，沿轨迹弧长均匀取 32 点，再以样本质心平移到原点。两笔距离由顺序对应点的二维平方偏差求均方根。这个对齐保留起点、行进方向、转角方向和纵横比，适合区分上划与下划。闭合手势换起点、旋转、漏绘一角以及多笔输入均会影响结果。

每类学习最多四个真实样本模板。首中心取总距离最小的笔迹，在远离当前中心的笔迹上补中心，再为每个就近分配的簇选一次中心样本。该类有完整且至少两位书写者时，按书写者留出重选模板；否则逐样本留出。每个留出样本记录与本类最近模板的距离。半径取这些距离的第 90 百分位乘 1.15，限于 [0.045, 0.33]。最近类超半径、或最近两类相对间隔低于 0.12 即送审。上限、下限和间隔是显式启发式参数。每类样本很少时，单笔纠错会明显放宽半径，需一起看误接受和复核量。

这是一款小词表工具。训练按类建立二次大小的距离矩阵，留出时重复选中心。推断只匹配保留下来的模板。当前没有多笔、压力、时间特征或任意起点旋转匹配。

## 核对公开评测划分（R1）

从项目目录运行以下命令。需要包含指定基线提交的本地 Git 仓库、POSIX shell、tar、diff 和 Python 3.10+。脚本校验基线项目树，在临时目录生成模拟 ZIP，对原版和当前版输入相同字节，重跑两版原有测试，并逐字比对保存的回执。此入口可离线运行。

```sh
sh protocol-r1/reproduce.sh
```

共同分母是 144 个训练单元和 1,920 个留出单元，其中已知类与词表外类各 960 个。每个指定的书写者、速度、类别、试次组合都应恰好出现一次。若提示 `missing`、`duplicate` 或 `unexpected`，应先查清报告所举的成员路径，再解释评分。详见[预登记及用例](protocol-r1/design.md)和[原版／修版合成回执](protocol-r1/receipt.json)。

16 个合成对照中，两版均接受 4 个正控。原版接受了 12 个反控中的 8 个，修版在评分前拒绝全部 12 个。一组留出样本保持 1,920 行和四个维度各自的计数，实际只有 1,918 个不同单元；另一组有 1,920 个不同单元，却拿意外类别替换了必需类别。前者说明单看边际总数会漏检，后者说明即使核对唯一 ID 数也不够。

独立审查者另行生成了 15 个 ZIP，并在实现提交 `635bde9065d089574ecf07e283861ecd91f0969a` 上检查。修版接受 3 个正控，拒绝 12 个反控。完整合成输入在原、修两版的 evaluate、replay、transfer 三条流程给出相同 JSON 内容。独立重叠对照中，两种坐标序列涉及 3 个训练单元、5 个留出单元，形成 8 对跨集同值记录。所有入选记录均保留。

对具备使用许可且摘要吻合的本地归档，`python3 -B evaluate.py --check-protocol ARCHIVE` 可仅核对协议。输出列出分母，并统计训练与留出间坐标逐点、同序相等的序列种数、两侧涉及的记录数以及跨集配对数。原始坐标同值只提示需要核查来源；确证泄漏还需来源链或测试信息参与训练、调参的证据。此检查保留所有合法单元。真实数据条款及参与者许可尚未核实，本工单的真实留出复跑仍待验。

## 在真人轨迹上检验（原版存档）

使用 Wobbrock、Wilson、Li 的 $1 单笔手势日志。原 ZIP 共 5,280 笔，含一位 pilot。固定用 s02–s07 六位书写者的 144 笔训练八个标签。s08–s11 四位书写者各自的三档速度、全部重复进入测试。另八类从未进入模板或阈值学习。划分与目标在首次评估前记录于[测试协议](evidence/protocol.md)。

| 方法 | 已知正确接受 / 960 | 已知误接受 / 960 | 已知待核 / 960 | 陌生误接受 / 960 | 陌生待核 / 960 |
|---|---:|---:|---:|---:|---:|
| 每类首个训练样本、强制匹配 | 794 | 166 | 0 | 960 | 0 |
| 完整模型模板、强制匹配 | 927 | 33 | 0 | 960 | 0 |
| Gesture Folio 启用复核 | 780 | 19 | 161 | 0 | 960 |

已知正确接受率 81.25%，陌生拒识率 100%，达到这次切分预设的 70% 和 75% 门槛。代价集中在少数形状：120 笔箭头有 58 笔送审，19 笔已知误接受全部来自 `v`。四位书写者各有 33–45 笔已知轨迹进入待核。八类词表外形状的结果不能外推到模仿已知手势的陌生笔划、其他书写方向、传感器或所有用户。[按书写者和类别计数](evidence/uw-results.json)

以下为原版归档时使用的命令。本轮复验使用上方离线合成入口。历史脚本在本地解析前验证 ZIP 的 SHA-256。

```sh
audit=$(mktemp -d)
curl -fL https://depts.washington.edu/acelab/proj/dollar/xml.zip -o "$audit/xml.zip"
python -B evaluate.py "$audit/xml.zip" > "$audit/result.json"
diff -u evidence/uw-results.json "$audit/result.json"
python -B replay.py "$audit/xml.zip" "$audit/casebook" > "$audit/session.json"
diff -u evidence/uw-session.json "$audit/session.json"
python -B folio.py inspect "$audit/casebook/session.db" 1
```

档案 SHA-256 为 `c5d81282e46571d813fdcab06d67ef96c848c736922deaba5189a9658b1e43f6`。文件未带正式数据版本号，以指纹固定本次快照。独立案例回放选取首个进入待核的箭头及首个进入待核的陌生类。真实样本 `s08/medium/arrow05` 被纠正为箭头，`s08/fast/delete_mark01` 按词表外归档。训练集从 144 增至 145，重开的模型接受已纠正的同一笔。该回放与上表的评测分开执行。[案例记录](evidence/uw-session.json)

## 需求、参照与来源

2026-12-02 查阅以下项目的官方文档与说明。实际运行的外部资料是 $1 真人 XML 数据；本项目自行实现了分类器、命令和数据管理。

| 参照 | 观察与落实 | 能力差距 |
|---|---|---|
| [$1 Unistroke Recognizer](https://depts.washington.edu/acelab/proj/dollar/) | 官方示例允许将一次误识别加入已有或自定义手势类，直接表明原型开发中存在对笔迹纠错的工作流。本项目让每次纠错可追溯到原始笔划、模型与重训结果。 | $1 示例直接在画布上采集。此工具以可导入的设备轨迹服务开发流程。 |
| [$P Point-Cloud Recognizer](https://depts.washington.edu/acelab/proj/dollar/pdollar.html) | 官方算法说明把笔迹当无序点云，能跨笔画数量、顺序、方向匹配。这里保留顺序，开发者可以为同一路径的反向动作分配另一命令。 | 不具备 $P 的多笔能力，也未与其实现做速度或准确率排名。 |
| [Gesturefy](https://github.com/Robbendebiene/Gesturefy) | 阅读 README 的鼠标动作、命令与轨迹反馈说明。已有软件用手势选择实际浏览器命令，说明错误接受具有操作后果。此处向调用者提供显式待核结果和审查证据。 | Gesturefy 集成了 Firefox 命令、录入与即时反馈；本工具面向采集之后的离线词表开发。 |

上述资料是公开的实际工作流证据。从中推断，集成者需要可重放的拒识与纠错；本项目未开展用户访谈。$1 和 $P 站点列出其**软件**的 New BSD License；$1 日志 ZIP 中未见单独的数据许可说明，因此交付仅保留下载配方、摘要及聚合计数。仓中演示笔迹和预训练模型均由本项目独立编写或从原创笔迹生成。Gesturefy 仓库标示 GPL-3.0，本项目未复用该实现。

作者负责 P08 的 CLI、识别器和实验。Python、SQLite 与 `unittest` 用于实现及验证，外部参照经网页阅读，XML 经过实际解析、训练与评测。版本证据见[阶段记录](evidence/stages.md)。

## 一次纠错能帮到其他人吗

运行 `python -B transfer.py /path/to/xml.zip` 可复现[按速度、跨书写者的对照](evidence/uw-transfer.json)。首次模型对于每档 320 个已知手势，快速书写正确接受 225 个，中速 279 个，慢速 276 个。用 s08 的一笔箭头纠错后，另三位书写者的 720 笔已知手势中，正确接受由 584 增至 607；720 笔陌生手势中新增了 3 笔误接受，均为 pigtail。箭头接受半径从 0.1308 放宽到 0.1683。这给集成者一个复核新模型的依据，长得像箭头的其他笔划可能也被放行。测量排除了纠错者的全部笔迹。

新导入的训练笔迹保留全部采样位置及次序，计算模板时才合并相邻重复点。已有数据库保持可读。旧版本导入时删去的重复位置只能从原采集文件找回；遇到相同 ID 的不同采样序列会报冲突。

[独立终审](../_lab/batches/20261201-003cd6c1/reviews/P08-final.md) · [批次作品与复验](../_lab/batches/20261201-003cd6c1/README.md)
