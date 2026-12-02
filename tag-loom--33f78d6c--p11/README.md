# Tag Loom · 档案分拣台

制像台发来一张工单，正文反复提到“临时档案”“处置期限”，末句才说明要留一份图像副本。Tag Loom 会给出处置组建议，同时列出支持和反对此建议的词。档案员可以改派制像组，写下理由，在下次训练时采用改判后的工单。

这个离线命令行工具面向有成批文本与既有分类样本的小型档案室。它输出供人确认的单一队列建议，支持撤回和重判。内置英文语料对应三个队列：数字化 `digitization`、保管与处置 `disposition`、库房设施 `facilities`。分类只使用正文；文件移动、销毁、鉴定或期限认定均由实际工作流程单独处理。

## 三分钟跑通

在本目录用 Python 3.10+ 执行。仅依赖标准库和 Python 随附的 SQLite，已在 Linux、CPython 3.12.14 验证。工作区放在支持硬链接和 SQLite 文件锁的本机目录；请选择尚未存在的演示目录。

```sh
python tools/demo.py ./desk-demo
python loom.py ./desk-demo/desk.sqlite show memo-047
python loom.py ./desk-demo/desk.sqlite queue
```

第一条命令实际训练、导入、改判、排除无关便笺并训练下一版。目录里可重开 `desk.sqlite`，逐行查看 `audit.jsonl`，编辑带有来源的 `training.jsonl` 或再次使用 `next.sqlite`。在原工作区查询 `memo-047` 可同时看到 `disposition` 建议和 `digitization` 人工标签。改判加一条训练样本，初始的 109 条变为 110 条。

### 逐步操作

以下命令适用于新的库名。收件、评估、查询、导出都支持断开网络运行。

```sh
python loom.py desk.sqlite train data/train.jsonl
python loom.py desk.sqlite route examples/inbox.jsonl
python loom.py desk.sqlite queue
python loom.py desk.sqlite show memo-046
python loom.py desk.sqlite review memo-046 --at 0 --label digitization --actor desk-A --reason "正文要求交付扫描图像"
python loom.py desk.sqlite review memo-044 --at 0 --exclude --actor desk-A --reason "餐饮便笺"
python loom.py desk.sqlite queue --all
python loom.py desk.sqlite export audit > decisions.jsonl
python loom.py desk.sqlite export training > updated.jsonl
python loom.py next.sqlite train updated.jsonl
python loom.py desk.sqlite diagnose --margins 0 1 4
python loom.py desk.sqlite evaluate data/holdout.jsonl
```

`queue` 先列待复核的弃答，再按前两类之间的分差排序。每次 `show` 展示原文、来源、至多八个贡献词、未知词、候选次选和历次审核。正贡献支持首选，负贡献支持次选。`proposal: null` 表示弃答，`candidate` 仍显示模型的首位候选。要修改已签的决定，重新看 `show` 取得最新 `revision`，再用该值提交 `--at`。旧版号会被拒绝，原始建议和历次人工决定都可追溯。

### 换成自己的文本

输入是 UTF-8 JSONL，每行一个对象。收件示例如下；训练样本再加一个字符串字段 `label`，至少需要两个类别。标签可自行命名。`id` 是稳定且唯一的工单号，`group` 是同一案件、来源条节或档案系列的共同标识，`source` 帮助审核者找回原件。收件和训练都只读正文，工作区会保存用户提供的原文。

```json
{"id":"desk-2026-11","group":"north-stack-inspection","source":"北库周检记录第 4 页","text":"A roof leak affected the shelving in the storage room."}
```

同一收件重复导入可安全重试。同号正文或来源改变、同一正规化文本换号、标签缺失等错误会使整批回滚。审核允许接受建议、指定其他已训练类别或排除超出范围的工单。训练导出保留初始样本、最新已确认的样本及其审核历史，待审和排除项留在审计导出中。对初始语料的更正应在训练导出中编辑，再创建新库。分开保存各版库即可追查旧模型的输出。

### 人工可以凭纸档判断的编号

仅有 `123-456/2026` 的收件可以按纸质原件签给处置组。`show` 和 `queue --all` 会给出人工标签及 `training_use: audit_only_no_terms`。训练导出保留这份工单的全文、标签、模型建议与签注，新库仍可导出这些来源记录。模型跳过其中没有可学习词项的行，建库回执用 `documents` 表示全部存档行数，用 `learned_documents` 表示实际贡献词频的行数，并以 `audit_only_ids` 点明被跳过的编号。陌生词仍然可以进入下一轮词表。如果初始语料的某个类别全部由纯数字或停用词构成，建库会要求补充有词项的样本。

[数字工单改判与再训练的实际回执](evidence/v2-number.json)

## 模型和拒答

`model.py` 从样本正文统计各类别词数，使用二值词频、加一平滑的多项式朴素贝叶斯和统一先验。训练时以 NFKC、大小写折叠、停用词处理和词去重生成特征；连续汉字取二元组。模型按每类已知词对数似然之和排序。重复同一个词不会放大权重。每个解释词的贡献是该词在首选与次选之间的对数似然差，显示按绝对值最大的八项。

默认至少需要 2 个已知词，已知词占比至少 0.35，首选与次选的对数分差至少 1；并列一直送审。这三个阈值可以在建库时用 `--min-known`、`--min-coverage`、`--min-margin` 调整。分差以自然对数计，不是预测正确率。模型标识由训练快照、分词及打分版本、阈值计算，可在重开数据库或审核导出时核对。训练只在单机进行，每次处理批次会从库中的快照重建词频，设计对象是小型档案台。

## 比较分差门槛与改判的作用

`diagnose` 只读取当前库的训练快照，每次把一个来源组整体留下，用其余组重新训练分类器。每个能评估的训练样本只作为留组样本打分一次，再按指定门槛统计建议、错误和弃答。若抽走一个组就使某类失去全部训练样本，报告将列出跳过的组、条数和缺失类别。入档但没有词项的样本列在 `audit_only_ids`。命令不会修改库的阈值。耗时随来源组数量与训练集规模增长。

在内置 109 段训练材料上，20 个来源组均可留出。保留相同的最低词数与词汇覆盖率，只改变最低分差，可观察审核量的变化。

| 最低分差 | 给出建议 | 建议有误 | 留给人工 |
| ---: | ---: | ---: | ---: |
| 0 | 102 | 10 | 7 |
| 1（当前） | 85 | 4 | 24 |
| 4 | 49 | 0 | 60 |

49 条中观察到零错误的数据量有限，不能保证新档案零误派。上表是训练集内的分组诊断；下一节的 42 段固定留出集独立报告。阈值没有根据留出结果调整。[每类、各来源组及阈值的原始输出](evidence/v3-diagnostics.json)

要观察一次人工纠正如何改变后续案例，先运行三分钟演示，再把同一份新便条交给新旧两版：

```sh
python loom.py ./desk-demo/desk.sqlite route examples/feedback-probe.jsonl
python loom.py ./desk-demo/next.sqlite route examples/feedback-probe.jsonl
python loom.py ./desk-demo/desk.sqlite show probe-copy
python loom.py ./desk-demo/next.sqlite show probe-copy
```

便条要求制像台复印时间表。初版弃答，分差为 0.361441；采纳 `memo-047` 的人工改判后，新版建议数字化，分差为 2.269878。此便条是专门编写的机制示例，没有参加训练或统计评估。[两版预测及贡献词](evidence/v3-feedback.json)

## 真实数据与结果

从 2024 年版美国联邦法规 36 CFR 摘取 151 段档案管理规定。以完整条节分组，20 节的 109 段用于训练，另 8 节的 42 段用于评估。标签来自所选条节的主题；正文之外的编号、来源和标签不作为模型字段。评估命令会检查 ID、正文及分组和训练集有无交叠。

| 留出集指标 | 默认模型 |
| --- | ---: |
| 给出建议 | 34 / 42（81.0%） |
| 建议内正确 | 33 / 34（97.1%） |
| 强制取首选时正确 | 38 / 42（90.5%） |
| 始终分配给训练样本最多的类别 | 15 / 42（35.7%） |

`36cfr-1236.52-p3` 属于数字化章节，正文却只交代临时档案应依处置授权管理；模型建议了处置组。这个错误体现章节主题与单段应送队列之间的差异。留出集和训练集同源，数字化有 57 条训练样本而处置仅 23 条。数据不足以推算真实机构收件准确率。六条原创工单检验流程，未计入上述评估。中文分词有离线回归用例；示例模型未使用中文档案训练。输入为纯文本，影像需自行转录。

[语料出处、逐条重建与许可](data/SOURCES.md) · [逐项预测与混淆矩阵](evidence/holdout.json) · [一次真实审核过程的输出](evidence/demo.json)

## 选题与验收

Paperless-ngx 的 Auto 工作流记录了档案类型从历史标注中学习的实际做法，也记录了少数类别和未建模类别造成的误配。Label Studio 允许在只读预测基础上创建人工标注。由此推断，小型离线档案室可能需要免部署且保留人工改派理由的分拣台。没有进行机构访谈，节省的审核时间尚未测量。对使用者可直接观察的量包括弃答量、建议覆盖率、需要改判的条数及下一轮训练样本的来源。

| 实际查阅的参照（2026-12-01） | 本作采用与尚有的差距 |
| --- | --- |
| [Paperless-ngx 的 Automatic matching](https://github.com/paperless-ngx/paperless-ngx/blob/main/docs/advanced_usage.md#automatic-matching) | 查阅其基于已整理样本分配标签、类型、存储路径的说明。这里只提供唯一队列；训练采用显式导出和重建，便于核对哪些改判进入下版。 |
| [Label Studio 的预标注工作流](https://labelstud.io/guide/predictions.html) | 查阅其只读预测和复制为新标注的格式。保留机器建议和人工版本链，当前实现面向文本单标签 CLI。 |
| [scikit-learn 的稀疏文本分类案例](https://scikit-learn.org/stable/auto_examples/text/plot_document_classification_20newsgroups.html) | 查阅其剔除头部、签名等泄漏线索及检查混淆矩阵的例子。本作按条节分组，额外公开弃答；样本规模较小，未进行跨机构评估。 |

本项目重点是低证据时弃答、保留可追溯的原判与改判，以及在相邻段落容易泄漏的语料上诚实评估。验收包括更换标签会改变预测、混合/陌生文本弃答、重开原判与改判并存、排除项不回流训练、冲突导入整批回滚和条节隔离评估。源码和原创工单遵循 MIT。法规摘录的权利依据见数据说明。负责人 `/root/p11`，目录 `tag-loom--33f78d6c--p11`。实现使用 Python 标准库、SQLite、公开工作流文档和 GovInfo 的官方 XML。

```sh
python -B tools/v0.py
python -B -m unittest -v
```

[迭代和验证记录](ITERATIONS.md) · [独立 V1 工作流审查](reviews/workflow-v1.md)
