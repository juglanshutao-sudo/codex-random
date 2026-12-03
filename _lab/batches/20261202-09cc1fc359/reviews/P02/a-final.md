# P02 · 甲审 V3 终审

评审甲 /root/review_a 未参与实现。按指定冻结提交 `daa5aa8fdc8b0341beca992f322ea8d5959667c0` 的项目快照单独运行，Python 3.12.14、Linux x86_64。

**A02 关闭。** 用初审中独立保存的 a-case.json 作为公开 CLI 的输入，运行 `study.py run --input CASE --lags 1 2 3 6 --lengths 100 10000`。二步 CK 残差为 0，CMI 为 0.19274475702175745 nat，与直接计算 ln2+.2 ln(.2)+.8 ln(.8) 的差小于 2×10⁻¹⁵。三步残差约 .18，六步约 .0648，清楚展示滞后长度使诊断不同。README 给出了该链的构造、可运行输入及分布条件。

`python -B chain_checks.py xor` 重做 16 个种子的训练/留出检查，在 100、1,000、10,000 三个训练预算二阶都赢 16/16。另跑 `chain_checks.py near` 和 `verify.py`，近可约链的稳态向量与细致平衡参照吻合，9 项校验通过。XOR 是正反例，保留 V1 中经验曲线和固定训练预算的适用范围。

本审范围内无待关闭事项。[实际命令结果和复算数据](a-final-evidence.json)
