# Folder Vote · 归档建议台

整理者输入一份已标注的相对路径清单，得到带有支持词、竞争类别和拒识理由的归档建议。确认或更正每行后，导出人工决定；这些决定可以直接参加下一次训练。全程只读取指定 JSON 清单，分类器不用打开、移动或复制清单提到的文件。

## 开始一次整理

在本目录用 Python 3.9+ 运行，无额外依赖。路径大小写在文件身份上保留，词元分析采用 Unicode NFKC 与 casefold。当前特征面向以空格、数字、标点或驼峰分隔的文件名；未做中文分词。输入应是原始收件路径，并人工给每条训练样本一个来源/命名模板分组，便于留出评估。

```sh
python folder_vote.py evaluate examples/labelled.json heldout.json
python folder_vote.py plan examples/labelled.json examples/incoming.json draft.json
```

打开 draft.json；保留每行预测数据，在 decision 填入 `{"label":"Design","group":"curator-a"}` 或 `{"skip":true}`。每行都需要明确决定。类别取自当前训练集。文件名或目录可能含私人信息，演示使用虚构清单。保存后的 [审阅示例](examples/reviewed.json) 中，编辑确认了 invoice 的财务分类，把 agenda-october 从会议更正为设计，并处理了两个拒识项。示范的人工决定说明流程，真实归类须由了解内容的人决定。

```sh
python folder_vote.py export examples/labelled.json examples/reviewed.json confirmed.json
python folder_vote.py feedback examples/labelled.json examples/reviewed.json learned.json
python folder_vote.py plan learned.json examples/next.json second.json
python -B -m unittest -v
```

export 只写已核准的路径、类别与组别。feedback 更新同路径的旧标注并纳入新标注，重复运行产生稳定训练集。输出通过临时文件替换；现有目标将被更新，输入/输出指向同一文件时拒绝。训练清单摘要能发现老计划与当前语料不匹配，编辑过的预测值会被重算发现。摘要用于绑定语料，无签名身份保证。

## 模型与实测

分别提取路径目录词、文件名词和扩展名，文件名权重最大。剔除与类别名称相同的词，按训练集文档频率估计平滑 IDF，将每条向量单位化再按类别形成单位质心。预测用余弦相似度排名，每个词的证据值是它对前两名分差的贡献。无已见文件名词、最高相似度低于 0.30、或领先不足 0.12 的项均留给人工。阈值是明确的启发式门槛，相似度未校准为概率；目录别名、部门简称仍可导致泄漏。

V0 核验纯类别目录与陌生名称不触发自动建议，invoice 触发 Accounts，新词 monotype 在加入一次人工标注后出现于贡献表。V1 贯通训练、建议、纠正、导出与重训，并测量分组留出。在 6 个虚构来源、54 条原创演示路径上，逐组训练其余五组，每条样本只测试一次。31 条获建议且与标注一致，覆盖 57.4%，其余 23 条拒识；全覆盖多数类基线命中 18/54。这是实例内表现，类别平衡、人工构造与共享词汇均限制外推。每次运行只使用本地 CPU，无外部模型服务或调用费用。

- [逐行留出结果](evidence/heldout.json)
- [训练前后的探查](evidence/probe.txt) · [待审计划](evidence/proposed.json) · [核准结果](evidence/confirmed.json) · [再训练后的建议](evidence/second.json)
- [单元与命令行测试](evidence/tests.txt)

## 需求、参照与差距

Paperless-ngx 的匹配工作流显示档案员需要从已标注文件学习标签并复核结果。本项目推断，尚未提取正文的目录清单也能给整理者提供有限线索。没有实地工时或真实组织数据，故不声称节约了多少时间。[Paperless-ngx 指南](https://github.com/paperless-ngx/paperless-ngx/blob/HEAD/docs/advanced_usage.md)

批次调研于 2026-12-01 读取了 Paperless 指南、scikit-learn 的稀疏文本分类样例和 fastText 的有监督分类教程。这里借用了可复核的人工标签流程、稀疏加权词项及训练/留出分离。代码是标准库独立实现。与上述参照的差距包括正文/OCR、成熟的特征工程、亚词建模与大规模吞吐量；本工具专注离线只读清单、差分证据和拒识。[scikit-learn](https://github.com/scikit-learn/scikit-learn/blob/HEAD/examples/text/plot_document_classification_20newsgroups.py) · [fastText](https://github.com/facebookresearch/fastText/blob/HEAD/docs/supervised-tutorial.md)

批次 20261201-62de97，P13，类别 E，负责人 /root/p13。演示路径、标签、实现、测试均为本项目原创，未打包其他项目的语料、模型或代码。

## 留出折、改名压力和反馈复测

V2 修复了留出一个来源后只剩一个类别时整份报告中断的问题。每折给出训练/测试样本数、训练标签、在训练中缺席的测试标签及可训练标记。不可训练的行均保留，其建议为空，计入未评估行数。单一来源的输入也能得到明示此局限的报告。真实分类和归档计划仍需要至少两个训练类别。两来源三行的[复现输入](examples/group-skew.json)会得到[两折均不可训练](evidence/group-skew.json)；回归测试另含一折不可训练、两折可训练的例子。

V3 在固定训练分组上，将同一留出路径分别保留原名、模拟扫描仪数字编号、模拟转发时添加 invoice 前缀。三个阈值条件依次为宽松 (0.15, 0.05)、默认 (0.30, 0.12) 与严格 (0.50, 0.25)。规则先改写测试路径再预测，标签和训练路径保持原值。下表每个单元格依次给出“正确建议 / 发出建议”；每种情形的总体均为 54，零建议时准确率无定义。

| 留出输入 | 宽松 | 默认 | 严格 | 默认阈值下，在相同获建议行上的多数类命中 |
|---|---:|---:|---:|---:|
| 原始命名 | 43 / 43 | 31 / 31 | 16 / 16 | 5 / 31 |
| 数字扫描件名 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 添加 invoice 前缀 | 18 / 46 | 18 / 43 | 15 / 19 | 18 / 43 |

仅凭命名规则可导致高置信误判。严格条件仍有四项误判，全部数字化的命名使系统完全拒识。每个条件提供一个错误/拒识样例及其词元贡献，见[原始输出](evidence/stress.json)。这些结果用于暴露失败模式，生产阈值仍采用原值，未测真实组织的准确率。

人工把 agenda-october 从 Meetings 改为 Design 并重训后，另一个未参与训练的 agenda-october-2 从建议 Meetings 转为拒识，领先幅度由 0.324916 降至 0.083526。这次反馈减少了一个可能的错误自动建议，一次纠正尚不足以让新文件直接取得 Design 建议。[更正前](evidence/before-feedback.json) · [更正后](evidence/after-feedback.json)

```sh
python -B folder_vote.py evaluate examples/group-skew.json skew.json
python -B folder_vote.py stress examples/labelled.json stress.json
python -B folder_vote.py feedback examples/labelled.json examples/reviewed.json learned.json
python -B folder_vote.py plan learned.json examples/after-review.json after.json
python -B -m unittest -v
```

[六项实测结果](evidence/tests-v3.txt)

## 最终验收

V3 代码版本 `59c93cebbf6d` 已完成独立复验。54 条合成路径留组评估，默认建议 31 条且均命中；统一前缀压力场景中 43 条仅 18 条正确。 [初审、修正与复验记录](reviews/README.md) · [项目元数据](project.json)
