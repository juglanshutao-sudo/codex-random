# 阶段记录

## V0 可行性

P16 在登记目录运行 `python evidence/probe.py`。两杆最小模型跨 24 个数量级的刚度倍率，比较绝对阈值和几何秩。六行输出保留了错误判为零秩的对照。按几何诊断结果决定继续实现完整装配。[原始结果](../evidence/v0-scale.jsonl)

## V1 端到端

P16 在 Python 3.12.14、NumPy 2.3.5 下完成真实 CLI 输入、三个单位制、多工况、反力恢复和机构诊断。先写输入与期望，记录 CLI 尚不存在时的失败。单位换算测试曾按位比较浮点数，改为物理量容差后通过。输入样例分别演示正常三角形、四杆侧移机构。

```sh
python lattice.py examples/three_joint.json > evidence/v1/three-joint.json
python lattice.py examples/four_bar.json 2> evidence/v1/four-bar-error.json
python benchmark.py > evidence/v1/sweep.csv
python -m unittest discover -s tests -v
python plot.py
```

99 个参数工况中得到 81 个解与 18 个有原因的拒绝。8 个入口测试通过。V1 独立审查候选以摘要文件锁定。`sha256sum -c evidence/v1/SHA256SUMS` 可在本目录核对候选。[测试](../evidence/v1/tests.txt) · [样例输出](../evidence/v1/three-joint.json) · [机构诊断](../evidence/v1/four-bar-error.json)
