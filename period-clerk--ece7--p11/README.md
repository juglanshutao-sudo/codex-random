# 断句抄手

把英文语料切成可逐字还原的句段。复核者可以查看一次断句依据了哪处标点、左右文和模型权重，在原文精确位置确认或取消句界，再把确认过的判断用于本地重训。

**试用**　进入本目录，用 Python 3.10+ 运行。实测环境为 CPython 3.12.14、Linux。所有命令仅需 Python 标准库，无网络调用、密钥、安装包和按次费用。

```bash
python3 clerk.py segment examples/model-v3.json examples/bulletin.txt --id glasshouse
```

输出 JSON 包含整篇的 `segments` 和按不确定性排序的 `review`。玻璃温室简讯是原创示例，队列中的 `kind` 指出日期、星期前的标题边缘、冒号及中断破折号。每项均可确认、导出并回灌。

另一份排练例稿中的 `Cue No. Xylophone` 在原模型里被切开。下表记录作者实际审阅的四处误断，位置均为标点末尾的 Unicode 码点偏移。`--apply` 对这份原文执行编辑决定；重训则学习这些例子，对将来的文稿估计概率。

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
python3 clerk.py train data/train.jsonl work/base.json --candidates punctuation
python3 clerk.py segment work/base.json examples/dispatch.txt --id rehearsal-notes -o work/review.json
# 编辑 work/review.json 中相应行的 decision。下面采用已实际填写的示例。
python3 clerk.py correct examples/dispatch.txt examples/checked.json work/feedback.json
python3 clerk.py train data/train.jsonl work/retrained.json --candidates punctuation --feedback work/feedback.json
python3 clerk.py segment work/retrained.json examples/dispatch.txt --id rehearsal-notes --apply work/feedback.json -o work/approved.json
cmp work/approved.json examples/accepted.json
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

模型减少了候选上的误切。21 处漏检全部发生在候选集合之外，例如标题、冒号或庭审中断式发言。原始模型只学习一串 `.?!。！？…` 后的断开概率，V3 扩展和剩余缺口见下表。英语以外仅验证 Unicode 偏移与基本符号处理。真实缺口与反例可见 [逐篇输出](evidence/v0.json)。验证与来源包括 [测量约定](evidence/protocol.md)、[迭代记录](ITERATIONS.md)、[资料和许可](SOURCES.md)。

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
PYTHONDONTWRITEBYTECODE=1 python3 v0.py > work/v0.json
cmp work/v0.json evidence/v0.json
```

## V3 结构候选的收益与代价

通用冒号、对话中断长横线、英文月日年日期末尾和完整星期名称前的边缘均可进入队列。用同一训练集的 71 个正例、225 个反例另训结构分类器，原句点权重保持相同。星期前的候选锚点长度为零，如日期行之前的标题结尾；提交的句段仍严格覆盖原文。

|评测集与用途|原 F1 → 扩展 F1|新增 TP / FP|FN 变化|完整队列数|规则基线 F1（全切 / 大写）|
|---|---|---|---|---|---|
|原 test 六篇，开发分析|0.9452 → 0.9581|10 / 5|21 → 11|228 → 275|0.9079 / 0.9283|
|另取官方 dev 六篇，独立文档检验|0.9792 → 0.9897|5 / 0|9 → 4|253 → 281|0.9457 / 0.9592|

原六篇的 21 个原漏检中，10 个被自动找回，2 个进入队列、仍需人工确认，9 个继续处于候选之外。精确率从 0.9857 降到 0.9644。新六篇的 9 个原漏检分别为 5、3、1。开发分析依据原错例确定方向，新六篇在规则与阈值固定后才使用。训练、原六篇、新六篇按文档 ID 和 NFC 文本指纹互斥。两组均以同一来源的三个英文体裁为范围。全部新增候选、两条原基线、逐篇指标及原漏检去向可复核。[方案](evidence/extension-plan.md) · [逐候选结果](evidence/v3.json)

```bash
python3 clerk.py train data/train.jsonl work/full.json
cmp work/full.json examples/model-v3.json
python3 clerk.py score work/full.json data/independent.jsonl -o work/independent-score.json
python3 study_extension.py > work/comparison.json
cmp work/comparison.json evidence/v3.json
```

新版模型用 NFC 规范化并折叠空白后的 SHA-256 检查同文异名。源文件 SHA-256、反馈校验、字符偏移和切分始终使用未经规范化的原文本。旧格式 `period-clerk.logistic.v1` 仍支持切段与已知位置的编辑。它只保存旧指纹，评分会提示用原标签重训；执行 `train --candidates punctuation` 可生成带新指纹的原标点方案。默认 `train` 使用 V3 的完整候选。

本项目 P11，类别 E，作者为本批次独立开发者 `/root/p11`。核心分类器见 [core.py](core.py)，命令入口见 [clerk.py](clerk.py)。V1 的作者验收覆盖训练、持久化、原文复核、回灌、输入错误与按文档计分。V1 独立评审发现的规范等价泄漏和接受稿命令问题已在 V2 修正；V3 作者复验见 [16 项测试](evidence/tests-current.txt)。

[独立审查、受审版本与复现记录](REVIEW.md)
