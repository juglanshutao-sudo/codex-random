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
