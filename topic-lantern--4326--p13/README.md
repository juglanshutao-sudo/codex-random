# 主题灯片 · 给文集编者的段落主题索引

一位编者准备为 85 篇《联邦党人文集》制作选读索引。这里有一份可以直接阅读的[中文命名索引](evidence/editor-index.md)。每个主题列出带权词语和来自三个不同篇章的代表原段；例如“立法、行政和司法的分工”可回查第 47、66、48 篇。编者可以修改主题名，再把待编入的段落投影到同一组主题上。

## 十分钟内复现

已在 Linux、Python 3.12.14 和固定版本科学计算库运行。首次安装需要联网，之后可在本地离线训练、阅读和推断；语料与结果均留在本机，模型调用费用为零。在本目录执行：

```bash
python -m venv /tmp/lantern-env
. /tmp/lantern-env/bin/activate
python -m pip install -r requirements.txt

# 从 67 篇训练材料重新拟合模型，同时评估 17 篇留出材料
python lantern.py fit fixtures/federalist.jsonl my-edition
# 从磁盘重新打开模型，处理一整篇未参与拟合或评估的材料
python lantern.py predict my-edition/model.json.gz --input fixtures/unseen.jsonl
# 立即试读一段自己的英文材料
python lantern.py predict my-edition/model.json.gz --text 'The Senate considers the appointment of officers by the President.'
python -m unittest discover -s tests -v
```

`my-edition` 必须是新目录。训练中断时临时目录不作为可用模型发布。可直接以 `evidence/edition/model.json.gz` 代替重新训练的文件。训练数据、固定拆分与原书提取方法见[语料记录](docs/corpus.md)。

## 编辑动作

1. 打开生成目录的 `index.md`。每张卡显示十个词的非负权重、三段整段引用、篇号、段号、源文件行号、投影系数及该段的主题份额。按绝对系数选代表，再限制每篇最多一段，避免一篇长文占满卡片。
2. 在电子表格中打开 `paragraphs.csv`，按主题份额或残差排序，回到输入行的 `id` 检查上下文。选读索引可由编辑补入、删减或批注。
3. 复制生成目录的 `labels.json`，把对应主题编号的空字符串换成自己的标题。运行下式生成带命名的 Markdown。指纹将名称绑定到训练结果，换模型后应重新审核。

```bash
python lantern.py render evidence/edition --labels fixtures/editor-labels.json > named-index.md
```

4. 为新材料运行 `predict`，输出每行一个 JSON。归一化系数 `shares` 表示各主题相对份额；`coefficients` 是非负最小二乘系数。`evidence_words` 取输入向量与胜出主题逐词乘积最高的词。`residual` 是原向量与重构向量的 L2 距离。份额不具有经过校准的概率含义，残差接近 1 提示大部分词向量仍未被解释。

### 导入自己的语料

每条 JSONL 记录为一个自然段，保留完整来源篇章作为 `group`。文件使用 UTF-8。样例如下（训练需要多个共享有效词项的段落，此行仅演示格式）。

```json
{"id":"essay03-p02","group":"essay03","split":"train","line":24,"text":"The powers of the legislature extend to these questions."}
```

整篇选择 `train` 或 `holdout`，各留至少一组。新段落 JSONL 只需 `id` 和 `text`。`--topics 6 --seed 1301` 为训练默认值。最少两主题，主题数不能超过训练行数或词数。只分析三字母以上的英语词，移除英语停用词，要求词出现在至少两个训练段中，最多保留 1,600 词。无有效词时 `predict` 返回 `no_vocabulary` 和 null 归属，含少量已知词时应结合 `coverage`（去停用词后已知词出现次数所占比例）复核。精确重复段落跨集、篇号冲突、损坏模型、空训练词表与输出目录已存在均会给出错误。

## 这份索引解释了多少

固定 628 个训练段、166 个整篇留出段。另取第 83 篇十段模拟新来稿。词表、平滑 IDF 和非负主题矩阵全部只在训练段拟合。TF 为 1+log(出现次数)，每个非零行按 L2 归一化。scikit-learn 坐标下降拟合 NMF，之后对各主题向量按 L2 归一化以消除尺度差，在固定基上用 SciPy NNLS 重新估计所有段的系数。

| 固定留出条件 | 单主题基线 | 六主题模型 |
|---|---:|---:|
| 有词覆盖的段数 | 166 / 166 | 166 / 166 |
| 整体相对重构误差，越低越好 | 0.97875 | 0.96987 |
| 拟合迭代次数 | 7 | 336 |

相对误差为所有有词留出行的残差平方和开根后除以原向量的 Frobenius 范数。零向量单列覆盖状态，不计作完美重构。基线共用词表、训练集、投影方法与留出数据。六主题相对降低 **0.91%**，17 个留出篇章各自有所改善。这个小幅差值仅描述低秩重构。历史主题的编辑正确率仍需人工判读；更多因子也意味着模型拥有更多自由度。[整体与逐篇指标](evidence/edition/metrics.json)

**一个会误导编辑的结果。** 第 83 篇专论陪审制度，其首段含有州法、宪制和审判词汇。模型把它投到“联邦与州的权限”（43.4%），已知词覆盖 68.9%，残差 0.982。第二段最高份额只有 31.1%，残差 0.994。本例显示自动标题的遗漏，应当回读原语境并由编辑定题。[十段原文](fixtures/unseen.jsonl) · [重开模型后的逐段归属](evidence/new-projections.jsonl)

对相同的留出段，换三个随机初值并对齐可交换主题后，首选主题的一致率为 65.1%–80.1%。暂移 13 篇训练文章后降至 59.6%。其中主题 5 很稳定，主题 3 需要重新审读。[重训稳定性审计](docs/stability.md)

## 研发与验证

- [V0/V1 阶段与复现命令](docs/iterations.md)
- [编辑需求、三个参照与差距](docs/references.md)
- [原书版本、许可、拆分和再生成步骤](docs/corpus.md)
- [可单独审计的主题和原段 JSON](evidence/edition/cards.json) · [逐段 CSV](evidence/edition/paragraphs.csv)
