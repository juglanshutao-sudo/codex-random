# 来函分拣台 · Dispatch Desk

将来函送往现有类目，复核犹豫或错分的建议，再从订正结果重建本地模型。每条预测能查出第一和第二候选的分数差、构成差值的词项，以及训练函件编号。示例训练语料是四类英文银行客服研究话语。软件也接受自备的中文或英文 UTF-8 JSONL。运行不需要账户、外部模型或网络；Python 3.10+，测试环境 Python 3.12.14。

## 亲自分拣一批

在本项目目录运行以下命令。选择新的输出路径可同时保留多轮模型。模型包含训练原文，适合在原资料有权存放的本地环境中使用。

```sh
mkdir -p work
python desk.py train data/train.jsonl work/model.json
python desk.py predict work/model.json data/inbox.jsonl work/queue.jsonl
python desk.py evaluate work/model.json data/test.jsonl work/eval.json
python desk.py correct work/model.json data/review.jsonl work/corrected.json
python desk.py predict work/corrected.json data/inbox.jsonl work/revised.jsonl
python -m unittest -v
```

打开 queue.jsonl。第一封换卡来函路由至 card_arrival；第三封问古籍的中文来函进入复核。第二封用 surcharge 询问收费却被送往不认识的取款，是一例自动接受后仍然错分的情况。第四封采用陌生说法，复核文件演示把它标为 cash_withdrawal_charge；重新预测时该条样本的候选及决定都改变了。这是对已标注样本的回读，不能当成新数据上的提升。

## 接入自己的语料

训练和评估文件每行有字符串 id、text、label；可加 source 记录出处。待分拣文件只需 id、text。订正时在人工确认的行填入 label 及 reviewed_revision（取自该预测的 revision）。已有 ID 可改标签但须匹配原文；新 ID 会加入训练集。所有变更一起应用，错版、未知类目或重复 ID 会报错。新增类目可通过 train 新建模型。模型记录过往订正和输入指纹，每条预测也保存版本。训练语料及其输出须根据原始数据权限存储。

## 算法和实测

模型对 Unicode 词元训练加一平滑多项式朴素贝叶斯。拉丁文本按词，汉字逐字；训练中没有出现的词显式列出。从类别文档数计算先验，已知词的计数乘条件对数似然产生分数。对最靠前两类相减得到各词证据；正负项恰好加总为分差。候选先验不同或词很少时，单看模型最高分类不可靠。采用固定规则：已知出现数至少 2、已知词占比至少 35%、前二对数分差至少 ln(4) 才自动路由。这些是工作阈值，未做概率校准。人工复核应兼顾高分抽查。

V0 以两类手算检验先验、词频和平滑能否追溯，四词词表下 fee 的条件似然比是 18/7，出现两次的分差为 2 ln(18/7)。V1 扩展到批量预测、同版本纠正、模型重开和留出评估。五项测试覆盖公式、中文切词、全未知拒识、归一化重叠过滤、纠正与失败保全。[测试输出](evidence/v1-tests.txt)

上游按 train/test 分开；对四个预选类保留全部训练 677 条与留出 160 条，各类留出 40 条。评估按 ID 与规范化词元序列剔除泄漏，本次剔除 0 条。最高分命中 159/160；151 条自动路由全部命中，另有 9 条交给复核。这个结果只涵盖已选的四个意图，并且没有在其他机构或真实业务中部署测试。固定规则仍可能接受域外输入。JSON 报告保存逐条决定、混淆计数和模型版本，可核实各分母。[留出结果](evidence/held-out.json) · [四封演示来函的证据](evidence/inbox-predictions.jsonl) · [修订后的证据](evidence/revised-predictions.jsonl)

## 自动路由会放过多少类目外来函

V3 从 Banking77 的其余 73 种意图各取一条英文测试来函，和原有 160 条四类留出样本一起评分。运行 `python curve.py work/risk-curve.json` 可复算 1、2、4、8、16、32、64 倍七档阈值。各档始终要求至少两个已知词、已知词占比至少 35%。下表的“倍数”指模型前两类对数分差的指数。[完整曲线和误收 ID](evidence/risk-curve.json) · [类目外来函](data/other-intents.jsonl) · [来源和许可](data/SOURCES.md)

| 前两类最低倍数 | 四类留出自动路由 | 其中错分 | 类目外被误收 |
| ---: | ---: | ---: | ---: |
| 1 | 160/160 | 1 | 73/73 |
| 4（分拣默认） | 151/160 | 0 | 34/73 |
| 16 | 142/160 | 0 | 15/73 |
| 64 | 123/160 | 0 | 9/73 |

在默认阈值下，类目外的 34 封被送入了四类队列。即使把阈值提高到 64 倍，仍误收 9 封，同时又有 28 封四类留出样本需要转人工。这 73 条均来自同一银行业研究数据集，每类仅一条，实际来函中各类的频率也可能不同。表中比例只描述交付样本。[七项测试记录](evidence/v3-tests.txt)

V2 修复了打开损坏模型时的错误处理。读取 `null`、缺字段或结构损坏的快照时，CLI 以退出码 2 报告模型错误，并保留已有输出。预测前还校验快照摘要。可用 `python -m unittest -v test_desk.Tests.test_malformed_models_fail_cleanly` 单独重演。[初次复现](reviews/D.md) · [测试源码](test_desk.py)

## 需求、参照及差距

* Paperless-ngx 的 Automatic matching 文档描述用现有标注自动匹配文档的具体流程。这里取其“历史人工归档帮助处理新文档”这一需求；本项目面向需要检查每次路由理由的文本管理员。实际查阅其文档源码；未运行完整文档管理服务器，也不提供 OCR 和归档存储。[Paperless-ngx 文档](https://github.com/paperless-ngx/paperless-ngx/blob/main/docs/advanced_usage.md#automatic-matching-automatic-matching)
* 实际阅读 scikit-learn 的 MultinomialNB 文档，以带平滑的离散计数模型为对照。这里输出前两类的逐项差值、未识别词与来源编号；训练全量重算，适用可存入内存的档案批次。[scikit-learn](https://scikit-learn.org/stable/modules/naive_bayes.html#multinomial-naive-bayes)
* 实际阅读 Label Studio 的预测模型与人工预标注流程，保留“建议与确认分开”，用带版本的 JSONL 交接人工决策。本工具不提供多人标注界面及一致性裁决。[Label Studio](https://labelstud.io/guide/ml.html)
* 实际检查 Banking77 的代码仓库、数据表、许可及两套原始分割。来源是公开意图研究任务，不能推断用户量。其中四类用于训练和类内评估，另外 73 类各有一个测试样本用于测量误收。[数据说明](data/SOURCES.md)

负责人 /root/p15，批次 20261201-d389ba24。实现、测试与四条演示来函为本项目原创，模型在本地用随附样本实训。

[独立评审记录](reviews/) · [版本与交付状态](project.json)
