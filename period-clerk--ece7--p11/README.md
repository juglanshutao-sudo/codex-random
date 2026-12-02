# 断句抄手

把英文语料切成可逐字还原的句段。复核者可以查看一次断句依据了哪处标点、左右文和模型权重，在原文精确位置确认或取消句界，再把确认过的判断用于本地重训。

**试用**　进入本目录，用 Python 3.10+ 运行。实测环境为 CPython 3.12.14、Linux。所有命令仅需 Python 标准库，无网络调用、密钥、安装包和按次费用。

```bash
python3 clerk.py segment examples/model.json examples/dispatch.txt --id rehearsal-notes --limit 4
```

输出 JSON 包含整篇的 `segments` 和按不确定性排序的 `review`。例稿中的 `Cue No. Xylophone` 在原模型里被切开。下表记录作者实际审阅的四处误断，位置均为标点末尾的 Unicode 码点偏移。`--apply` 对这份原文执行编辑决定；重训则学习这些例子，对将来的文稿估计概率。

|偏移|原文片段|原模型分句概率|重训概率|编辑决定|
|---:|---|---:|---:|---|
|41|p.m. Iris|0.926|0.593|连写|
|72|No. Xylophone|0.623|0.323|连写|
|129|Capt. Moss|0.980|0.822|连写|
|150|No. Lantern|0.623|0.321|连写|

## 从训练到交付

下面的命令在当前目录下的 `work` 里生成文件。仓内保留原文、可直接载入的权重、原始队列、作者填过的队列、四条审核标签、重训预测及执行编辑决定后的句段。可对照 [examples](examples/)。

```bash
mkdir -p work
python3 clerk.py train data/train.jsonl work/base.json
python3 clerk.py segment work/base.json examples/dispatch.txt --id rehearsal-notes -o work/review.json
# 编辑 work/review.json 中相应行的 decision。下面采用已实际填写的示例。
python3 clerk.py correct examples/dispatch.txt examples/checked.json work/feedback.json
python3 clerk.py segment work/base.json examples/dispatch.txt --id rehearsal-notes --apply work/feedback.json -o work/approved.json
python3 clerk.py train data/train.jsonl work/retrained.json --feedback work/feedback.json
python3 clerk.py segment work/retrained.json examples/dispatch.txt --id rehearsal-notes -o work/after.json
python3 clerk.py score work/retrained.json data/holdout.jsonl -o work/score.json
```

- 训练资料为 UTF-8 JSONL。每行一个完整文档，例如 `{"id":"note-1","text":"Dr. Moss left. Why?","ends":[14,19]}`。`ends` 列出**所有**句末的半开端点，须有序且唯一。训练集整体需要有内部句界正例和反例。未出现候选的金标仍参与评分。
- 新文档用 UTF-8 原样读取，CRLF、组合字符和首尾空白均保留。`start`、`end`、`mark_start`、`mark_end` 都是从零起的 Python 字符串索引。句后空白归入后一段，尾部空白纳入末段。连续拼接 `segments[].text` 可还原原文。带闭引号的 `end` 位于闭引号之后。`mark_end` 位于标点串末尾。JavaScript UTF-16 和字节位置需要另行转换。
- `p_boundary` 是稀疏逻辑回归得分，固定阈值 0.5。队列按得分到 0.5 的距离排序。`largest_logit_terms` 列出绝对权重最大的三项；正值支持断开。分数未经独立概率校准。有未断开的候选，也有模型误判为高置信的缩写。默认保留全部候选，`--limit N` 只限制队列长度。
- 将 `decision` 填成整数 1（分开）或 0（连写）。保留 `null` 会跳过该项。`correct` 校验原文 SHA-256 和候选偏移，把确认的行写入反馈。可为不同文稿重复传 `--feedback`，同一训练文档的反馈会覆盖对应标签。重训只将新增文稿的已审核位点列为训练样本。`--apply` 可直接交付严格遵循人工决定的句段。源文件改变后请生成新队列，重新确认。
- 训练器以 UTF-8 源文本、标签和固定种子学习真实权重。模型 JSON 保存特征权重、训练文档标识、内容指纹和正负样本数。推理完全在本地。模型词汇特征可能包含训练材料的词语，反馈和复核 JSON 带原文或片段，应按原语料的可见范围保管。
- 缺模型、JSON 错误、源文本版本不匹配、冲突反馈、输入输出同路径与训练/留出重叠均以状态 2 退出。可输出到新路径重试。空文档产生空句段列表，无终止标点的末段仍交付。命令帮助可用 `python3 clerk.py --help` 或子命令的 `--help`。

## 需求、实测与边界

NLTK 的公开用例展示 `Mr. Smith`、人名中间首字母和小写开头句，还指出目标域变化会使预训练参数不适用。spaCy 将可训练的句界作为独立处理环节。编辑逐项修订新领域文本属于本项目的工作流假设。6 份真实留出文档里实际观察到了 `D.C. Circuit` 和判例名 `v. Jacobs` 处的误断。这里有可核对的工作场景和文字错误，尚无编辑用户访谈或节时测量。[NLTK Punkt 文档](https://www.nltk.org/api/nltk.tokenize.punkt.html) · [spaCy SentenceRecognizer](https://spacy.io/api/sentencerecognizer) · [实测误差](evidence/v0.json)

选取 UD English GUM r2.16 的 court、news、speech 三类。沿用原树库的整篇划分，36 篇训练，6 篇留出。每篇句子用一个空格重建正文；报告偏移指向分发的重建文本。训练有 1,442 个正例、114 个反例。实际留出结果如下。排除必然交付的文尾；非候选处的漏检也算 FN。

|方法|TP|FP|TN|FN|Precision|Recall|F1|
|---|---:|---:|---:|---:|---:|---:|---:|
|本地监督模型|207|3|18|21|0.986|0.908|0.945|
|空白＋英文大写或开引号规则|207|11|10|21|0.950|0.908|0.928|
|每个候选处分句|207|21|0|21|0.908|0.908|0.908|

模型减少了候选上的误切。21 处漏检全部发生在候选集合之外，例如标题、冒号或庭审中断式发言。此版只学习一串 `.?!。！？…` 后的断开概率，普通段落换行和标题句界不能通过候选队列补入。英语以外仅验证 Unicode 偏移与基本符号处理。真实缺口与反例可见 [逐篇输出](evidence/v0.json)。验证与来源包括 [测量约定](evidence/protocol.md)、[迭代记录](ITERATIONS.md)、[资料和许可](SOURCES.md)。

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_clerk
PYTHONDONTWRITEBYTECODE=1 python3 v0.py > work/v0.json
cmp work/v0.json evidence/v0.json
```

本项目 P11，类别 E，作者为本批次独立开发者 `/root/p11`。核心分类器见 [core.py](core.py)，命令入口见 [clerk.py](clerk.py)。V1 的作者验收覆盖训练、持久化、原文复核、回灌、输入错误与按文档计分。独立评审和后续深化记录随批次推进。
