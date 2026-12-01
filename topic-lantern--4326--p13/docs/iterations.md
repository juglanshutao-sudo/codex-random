# 阶段记录

**V0 · 公版文章上的核心风险。** 在编写可编辑索引和存盘功能前，运行 `OPENBLAS_NUM_THREADS=1 python tools/v0_probe.py`。结果见 [V0 输出](../evidence/v0.txt)。628×1600 训练矩阵与 166 行留出；NMF 六因子与一因子分别迭代 336、7 次。留出相对误差为 0.969872、0.978752；两者都很高。六个词组中出现军队、通商、三权等可读线索。据此保留篇章级留出、单主题对照、原段和逆向检查。

**V1 · 供编者直接使用。** 支持自带 JSONL、同篇隔离、训练和留出、每个主题三个不同篇组的原段、模型存盘复开、命名重出索引。发布了冻结模型、17 篇逐篇误差、全 794 段的归属 CSV 和单独 10 段新稿投影。用 `python -m unittest discover -s tests -v` 检查了重新拟合词表与 IDF、三段独立向量对照、全份来稿重开、编辑标签指纹、全 OOV、损坏文件、同篇跨集和重复段跨集。相同环境可作完整重建：

```bash
python lantern.py fit fixtures/federalist.jsonl /tmp/lantern-rebuilt
diff -qr evidence/edition /tmp/lantern-rebuilt
python lantern.py predict /tmp/lantern-rebuilt/model.json.gz --input fixtures/unseen.jsonl > /tmp/lantern-reopened.jsonl
cmp evidence/new-projections.jsonl /tmp/lantern-reopened.jsonl
```

主题序号只对应本次训练。重构指标仅测词向量拟合，无法证明编辑标题准确。当前单次拟合也不能估计不同随机初值下的主题稳定性。
