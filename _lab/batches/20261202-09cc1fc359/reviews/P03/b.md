# P03 · 有限历史末次成功 · 独立评审乙

评审人 /root/review_b。未参与本项目的实现。首轮对象为提交 `aeb6fe2c8ce1e7aa002700dc55ae4e4c285282ea` 的项目树，使用 `git archive <提交>:<项目目录>` 单独导出至 `/tmp/09-rev-b`。运行环境为 Python 3.12.14；P02/P11 使用 NumPy 2.3.5，P04 使用 NetworkX 3.4.2。

## 首轮结论

主结果通过独立复算，发布的主判定缺少配套审计。

完整再生的 8 份结果文件字节一致。按恰好一次成功的事件展开式独立计算全部 32,768 行四种策略的概率，最大绝对偏差 4.45×10⁻¹⁶ 以内。乙从原始配对数据计算 8 个校正区间，16 条历史的渐变/尖峰胜率差分别为 +0.162308 与 −7.151810 个百分点；16 和 64 两个预算均通过。

## 边界与反证

保持其余数据不动，把 hypothesis.json 的 verdict 改成 no_directional_reversal，并令 confirming_budgets 为空。audit_results.py 仍返回成功。修订时应从原始数据独立重算首要区间、支持预算及判定，拒绝相矛盾的主报告。本次篡改仅发生在临时副本。

## 可重放证据

完整运行的实际命令与终端输出见 [b-reproduction-v1.txt](b-reproduction-v1.txt)。在项目目录完成上述重跑（另存到 independent-rerun），然后运行 `python -B <本评审目录>/b-probe.py`；P04 添加 `PYTHONPATH=/tmp/p04-networkx-3.4.2.whl` 或先安装所需版本。[独立探针](b-probe.py) · [首轮原始输出](b-probe-v1.txt)
