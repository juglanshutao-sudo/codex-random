# 名录对簿 · Match Folio

离线核对两册名录。用独立标注样本训练字段匹配模型，查看每个字段给出的证据，在 CSV 中接受、驳回或重开配对。每条人工决定带来源条目、审校人和修订记录。内置资料为虚构工坊名录。

在本目录运行，需 Python 3.10 或以上版本，仅使用标准库。演示输出目录必须是新目录。

```sh
python -B demo.py /tmp/folio-first-reading
python -B evaluate.py
python -B evidence/spike.py
python -B folio.py --help
```

手动操作从训练单独的模型开始。

```sh
mkdir my-reading
python -B folio.py train data/train_L.csv data/train_R.csv data/labels.csv my-reading/model.json
python -B folio.py open my-reading/model.json data/heldout_L.csv data/heldout_R.csv my-reading/case.db
python -B folio.py review my-reading/case.db my-reading/round0.csv
```

用 CSV 编辑器打开 `round0.csv`，只改 `decision` 和 `note`。同一端的多个候选不能同时接受。`suggested=yes` 是全局一对一建议，只有手动 `accept` 才会进入发布表。`reject` 排除候选，`pending` 重开决定，允许仅保留要处理的行。保持证据列原文和数字格式。

```sh
python -B folio.py apply my-reading/case.db my-reading/round0.csv --editor "一校"
python -B folio.py export my-reading/case.db my-reading/release1
python -B folio.py review my-reading/case.db my-reading/round1.csv
```

下一轮使用新表。将原来接受或驳回的行改为 `pending` 即可重开。每次导出使用新目录，包含接受的配对、未链接的两侧记录、历次人员决定及带文件哈希的模型与参数清单。实测示例见 [输出记录](evidence/v1-workflow.txt) 和 [审计 CSV](evidence/sample-history.csv)。

两个条目没有任何双方都填写的比较字段时，表中仍能看到先验概率；四个字段均显示 `missing`，系统不会为这对条目给出配对建议。研究依据与三个工具对照见 [选题记录](evidence/research.md)。

## 审核一笔配对的替代方案

选一条当前仍有建议配对的左侧记录，运行 `python -B alternatives.py my-reading/case.db 左侧ID`。程序暂时禁止这一条建议，再次求解整份名录的一对一分配，列出因此撤下和新增的所有配对、原始页号及总权重变化。相同总权重可以产生另一组同样优的分配。输出的权重损失衡量本案模型偏好两个方案的程度；它没有经过错误率校准。命令只读案件。

演示流程走完第二轮后，替代配对样例见[反事实核对单](evidence/alternative.json)。版本过程与实测范围见[阶段记录](evidence/stages.md)。使用 `python -B -m unittest -v` 重跑模型、审计和替代分配检查。

## 换成自己的名录

两册都用 UTF-8 CSV，首行为 `id,name,year,place,trade,source`。每册内 `id` 唯一，`source` 填可重查的卷、叶、条目位置，二者必填。四个比较字段分别是名称、四位年份、地点、行当，缺项留空。两册各限 250 条，每个实体在每册至多出现一次。可将两份格式不同的原表映射到这六列，再用 `open` 开案。

训练标签用 `left_id,right_id,match`，其中两端 ID 引用**训练册**，`match` 取 1 或 0，两类都要有。每个正例须满足同样的一对一约束；负例应代表待比较的非匹配对。可运行 `python -B make_data.py 新目录` 重生成附带的两套样本、标签和留出真值。样本和生成器均为本项目原创，第三方资料仅用于方法对照。

开案时可追加 `--overlap 0.75 --threshold 0.50 --floor 0.02` 调整默认值。`overlap` 是预期较小名录中可对齐的比例，除以较大名录条数即为任意一对的先验。模型把各非空字段的似然比转换为以 2 为底的对数再加上先验对数赔率。`threshold` 是参与最优分配的最低模型概率，等于阈值时也纳入。`floor` 控制核对表显示范围；如需查看全部配对，使用 `--floor 0`。训练标签来自另一类名录时，需要重新检验分数和阈值。

本样本的留出真值共 48 对，模型建议 46 对正确、2 对错误，漏 2 对；唯一的精确名称和年份基线得到 20 对正确、0 对错误，漏 28 对。完整 71 行核对表含全部 48 对真值。证据、范围和已修复的问题见[留出评估](evidence/v1-evaluation.json)和[独立复验](reviews/README.md)。
