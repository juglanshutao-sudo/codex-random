# P15 来函分拣台 · 独立终审通过

评审者 `/root/check_d` 未参与实现。以下记录来自冻结提交 `61afe625692af72ea6b0cd543125c3253c0c5e91` 的临时导出项目，Linux / Python 3.12.14。

```sh
python -B -m unittest -v
printf 'null' > bad.json
printf 'KEEP' > queue
python -B desk.py predict bad.json data/inbox.jsonl queue
test "$(cat queue)" = KEEP
python -B desk.py train data/train.jsonl model
python -B desk.py predict model data/inbox.jsonl base-preds
python -B desk.py evaluate model data/test.jsonl eval
python -B desk.py correct model data/review.jsonl revised
python -B desk.py predict revised data/inbox.jsonl new-preds
python -B curve.py report
cmp base-preds evidence/inbox-predictions.jsonl
cmp eval evidence/held-out.json
cmp new-preds evidence/revised-predictions.jsonl
cmp report evidence/risk-curve.json
python -B desk.py predict model data/test.jsonl ins
python -B desk.py predict model data/other-intents.jsonl ous
```

**初审 D 的坏模型已闭环。** 四字节 null 输入退出 2，标准错误指出模型快照应含 format、rows、history、revision，没有 Python 调用栈，原有队列仍为 KEEP。7/7 测试通过，包含九种坏模型、过期订正与输出保全。训练、预测、订正、留出评估及曲线均可重建，以上四次文件比较全部通过。

**逐行复算阈值。** 用独立读表脚本处理 ins 和 ous，每一档仅保留已知词数达标且 margin_log_odds ≥ ln(该档倍数) 的预测，与各自真值比较。每档类内路由数、类内错误 ID 和域外误接 ID 列表与交付相同。4 倍处也直接比对 CLI 的 decision 字段。域外每个类别只抽一条，分母为 73。

| 最小赔率倍数 | 类内自动路由 / 160 | 自动路由中错误 | 域外误接 / 73 |
| ---: | ---: | ---: | ---: |
| 1 | 160 | 1 | 73 |
| 2 | 153 | 0 | 54 |
| 4 | 151 | 0 | 34 |
| 8 | 147 | 0 | 25 |
| 16 | 142 | 0 | 15 |
| 32 | 135 | 0 | 11 |
| 64 | 123 | 0 | 9 |

**核对研究数据来源。** 从下列固定上游版本取 train.csv 和 test.csv，SHA-256 分别以 `b06e26ac6755`、`d12d6e3bc4c3` 开头，完整摘要与 SOURCES.md 相符。用 csv.DictReader 解析原表，每条按 ID 的原始记录号对照，677 条训练、160 条类内测试和 73 条域外切片的文本、类别及源行号均相符。仓内含 CC BY 4.0 许可。该四类子集上的留出最高候选正确 159/160，默认阈值也会在域外样本中误接 34/73；本次未评估其他机构或线上业务。[固定来源](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data) · [交付曲线](../evidence/risk-curve.json) · [初审](D.md)
