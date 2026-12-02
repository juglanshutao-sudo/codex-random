# Needle Align · 双语句段对齐

把一份原文和一份没有时间戳的译文重新配成可复核的翻译记忆。训练时提供少量已确认的连续句段，工具学习两种语言的长度比例、波动和分合概率。使用时输入两份 UTF-8 文本，每行一段；先看最容易错配的行，再锁定人工决定、重新对齐并导出 TMX。运行只需 Python 标准库，实测 Python 3.12.14。训练和推断在本地完成，外部推理调用与按次费用均为零。

OmegaT 的译者工作手册描述了一个具体需求：客户在项目外修改过译文，译者需要把现有双语文件重新对齐并转成翻译记忆。Needle Align 针对已经导出为纯文本且顺序基本一致的文件提供可重复的批处理流程。[OmegaT 工作实例](https://omegat.sourceforge.io/manual-latest/en/chapter.instant.start.guide.html) · [OmegaT 文件对齐流程](https://omegat.sourceforge.io/manual-standard/en/chapter.windows.and.dialogs.html)

## 试用一次

在本项目目录执行。示例 en 和 fr 来自留出开发集的《撒母耳记上》，分别含 18 和 17 段。训练集由另外五部书组成。

```sh
python -B cli.py train data/train.json -o model.json
python -B cli.py align model.json examples/review.en examples/review.fr -o draft.json
python -B cli.py review draft.json
python -B cli.py score draft.json data/dev.json 1SA-1
python -B cli.py align model.json examples/review.en examples/review.fr --locks examples/locks.json -o checked.json
python -B cli.py score checked.json data/dev.json 1SA-1
python -B cli.py export checked.json --source-lang en --target-lang fr -o memory.tmx
```

开发样例中，同一人物对汉娜的两次挑衅使用近似词句。初稿把第一段法文当作无对应插入，边后验为 0.307，又把相邻两段英文合并。检查文本后锁定英文第 7 段与法文第 6 段，其他链接自动重算。正确链接从 14/16 增至 16/16。这里用已知答案模拟人工决定，仅用于演示纠错。仓库保留了 [初稿](examples/alignment.json)、[锁定文件](examples/locks.json)、[复核结果](examples/corrected.json) 和 [16 单元 TMX](examples/review.tmx)。

## 自己的文本和训练样本

将同一份文档的两种语言各存一份纯文本，每行一个句段，不保留空行。训练 JSON 是文档数组，每个对象含唯一 id 和按原文顺序排列的 links。每个 link 提供 s 和 t 两个字符串数组，允许 1∶1、1∶2、2∶1、2∶2、1∶0 和 0∶1。示例允许仅一侧有句子的遗漏链接；已发布训练摘录只实际观察到前三种，其他类型通过平滑得到正概率。最小训练样例：

```json
[{"id":"manual-A","links":[
  {"s":["Close the gate."],"t":["Fermez la porte."]},
  {"s":["Wait here.","Keep quiet."],"t":["Patientez ici en silence."]}
]}]
```

输出 span 形如 `[源开始, 源结束, 译开始, 译结束]`，零起点、右端不包含。用 review 显示的 document_sha256 和自己确认的 span 编辑一份锁定文件。空列表表示全自动。锁定区间按两侧出现顺序排列，不能重叠；区间之间可以留空，求解器会补齐。被锁定的行显示 locked，后验为 1，表示人为约束。改变任何输入行后原锁定文件会被拒绝。要保守地导出，给 export 加 `--locked-only`，或用 `--min-posterior 0.9` 筛选；单侧空缺始终跳过。输出 JSON 和 TMX 可用 `-o` 写入文件或直接从 stdout 获取，错误通过 stderr 和退出码 2 报告。

## 模型和歧义

1. 按 Unicode NFC 规范化并计非空白字符。每个两侧都有文本的金标链接贡献一条译文/原文长度比的对数。指数化均值得到 ratio，标准差加下限 0.12 防止小样本除零。六种步长的频率用 0.5 伪计数平滑。
2. 图上结点是两侧已经消耗的行数。边的代价等于负对数先验加长度残差平方的一半，残差以训练标准差为单位；单侧缺失只收取步长代价。两条最低总代价路径由动态规划精确求得。路径总权重按 exp(−总代价) 定义，前向与后向累加给出边出现于所有可能路径中的模型后验。
3. 每次锁定把图切为连续子问题。全局第二条路径来自某一块的最小替换差。锁定边成本记零，所以总代价用于比较相同约束下的路径。只有一条可行路径时 alternative 为 null。
4. 长度相近的错配、术语换写和段落重排可能绕过检测。后验对应该评分模型；现实译文错误率需要独立标注验证。每个无锁区间占 O(源段数 × 译段数) 时间和空间，最多 250,000 个格点。达到上限时程序会提示在已核实的对应位置分块。

## 整部书留出评测

```sh
python -B cli.py evaluate examples/model.json data/test.json
python -B evidence/diagnose.py
python -B -m unittest discover -s tests -v
```

3 部书各 16 个金标链接，比较同一批输入上的严格区间匹配。每个预测须同时命中两侧起止点。固定 DP 使用完全相同的六类步长、搜索和误差公式，固定 ratio=1、σ=0.25，常见 1∶1 的先验为 0.86。行号基线逐行配对，较长一侧余下的行标为缺失。训练使用 80 个链接，学得 ratio=1.01925、σ=0.13431。evaluate 检查文档 ID 与完整文本指纹，重命名相同内容也会拒绝。摘录交叉或转述仍需人工排查。[数据来源与选择规则](data/SOURCES.md)

| 系统 | 正确 / 预测 / 金标 | 精确率 | 召回率 | 微平均 F1 |
|---|---:|---:|---:|---:|
| 行号 | 20 / 56 / 48 | .3571 | .4167 | .3846 |
| 固定参数 DP | 45 / 48 / 48 | .9375 | .9375 | .9375 |
| 训练参数 DP | 46 / 49 / 48 | .9388 | .9583 | .9485 |

相对固定 DP 多命中一个链接。三个错误预测均在 DAN-1，最高错误后验 0.709；在这批样本中，阈值 0.8 保留 44/49 个预测，保留项全部命中。另做 48 次删节压力测试，每次从某一测试文档移除一节译文。55 个应判缺失的英文段中，训练 DP 命中 27 个，固定 DP 命中 20 个。重复使用同三份文档的扰动试验无法估计跨语域效果。热身、训练和留出数据均来自同一对公有领域译本，同长而语义不同的候选仍需译者读原文。[逐文档结果](evidence/holdout.json) · [删节和后验诊断](evidence/diagnostics.json)

## 与已有方法的关系

| 实际查阅的参照 | 技术取舍与可核对差距 |
|---|---|
| [Gale 与 Church，1993](https://aclanthology.org/J93-1004/) | 借鉴以双语长度估计链接和动态规划搜索。这里按已校准样本拟合对数长度比分布，保存来源指纹和全局次优解。固定 DP 是本仓库的消融基线。 |
| [Hunalign README](https://github.com/danielvarga/hunalign) | Hunalign 可利用词典或从初始链接估计词典后重对齐。此实现利用人工锁定处理局部歧义，推断输入仅有长度与步长先验，遇到同长异义内容时能力受限。 |
| [Vecalign，2019](https://aclanthology.org/D19-1136/) | 论文以跨语言句向量和近似搜索处理较长文档。本文工具在受限网格上精确枚举路径质量，并给出条件后验；算法和规模属于不同取舍。 |

上述对标基于原论文页面和维护者文档。实际跑过的系统比较见本仓库两种基线；尚无 Hunalign 或 Vecalign 的同数据性能测量。

## 版本、审查与复现

| 阶段 | 可重放的结果 |
|---|---|
| V0 | 从五部书实际拟合长度和先验；独立开发书 14/16 个区间命中，并有另一条路径可供核对。[模型与原始计数](evidence/v0.json) |
| V1 | 完成训练、推断、弱链接排序、锁定、重新评分和两种基线比较。独立评审基线为 43668e2。[纠正前](evidence/before.json) · [纠正后](evidence/after.json) |
| V2 | 评审发现已存链接倒序也能得满分，以及更名可绕过留出检查。修复整条路径覆盖、内容和单调性校验，并保存无 ID 的文档内容指纹。[独立问题与复验](docs/review-p12.md) |
| V3 | 补上 TMX 复用出口、按置信度和人工决定过滤、XML 往返验证。有限图穷举核对边后验及次优路径，并测量删节和过滤错误。[复现测试](tests/test_paths.py) · [压力测试源码](evidence/diagnose.py) |

主实现为 [推断与训练](needle.py) 和 [CLI](cli.py)。P11 由 /root/p11 实现，/root/p12 独立复验。已用 ElementTree 重新读取 TMX 并检查两种语言和每单元文本；未在桌面翻译软件内执行导入。已测版本与校验和见 [交付证据](evidence/release.txt)。
