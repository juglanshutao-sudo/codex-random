# P02 最终独立复现与反例审查

项目 `20261202-c7a91-P02`，审查任务 `/root/review_replay`，冻结提交 `9f7e528ae025ca710cda368110aab334dd8a01bf`。用 `git ls-tree -r` 及 `git hash-object` 逐项验证版本后，在新的独立临时目录从头运行。运行时为 Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8；需要 SciPy 的项目使用 1.17.0。

```sh
python -m unittest -q
python study.py run --out ../p2-main
python study.py reference --out ../p2-reference
python study.py replay --shift 1 --block 0 --out ../p2-demo
python study.py replay --seed 115621 --shift 1 --block 0 --include-reference --out ../p2-demo-ref
python verify_core.py ../p2-rational.csv
```

11 项测试通过。与 `evidence/study/`、`evidence/reference/` 对照，两份块表各 1,600 行逐字段相同，JSON 全部一致，图逐字节一致。主场景单块回放的 512 行与 `evidence/demo/targets.csv` 一致。原三个单侧下界为 0.178000、0.907253、0.997598，均通过 `protocol.json` 的门槛。

原故障直接复测：`radii(range(1,20),[c]*19,[c],.9)` 对 c=1、0.01、1.1、1e−300、1e300 均返回 18。V0 的 60 个精确量例全部吻合。我另以 `Fraction.from_float` 构建独立累计质量，比较 14 个异权得分、四种数量级、四种测试质量（包括相邻浮点值），16 组均与核心函数相同。

新种子 115621、δ=1 时 Q4 的真尺度归一化覆盖 0.904613，加权覆盖 0.749932。将同一批 400 个块的 `q4_normalized_hit − q4_weighted_hit` 求和后除以 Q4 总样本数，独立算得增益 0.15468074330904982，与报告一致。逐块重抽 5,000 次的探索性区间 [0.145224, 0.164414] 描述此差异。真尺度全体覆盖 0.904517，有限率 1；这是已知条件尺度模型的诊断，实际尺度估计和所有子组的同时保证尚待研究。

**验收：通过。** 上轮权重临界点故障已修复，主结果与追加试验均可复现。
