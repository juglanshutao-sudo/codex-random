# 实现与证据记录

* **V0，2026-12-02 UTC。** 先冻结数值协议，再用标准库标量原型测试最可能失效的边界。执行 `python probe.py`。两条件各 30,000 次，h=4、φ=0 普通反演命中 28,614 次，φ=0.5 降为 0 次，半步扩张分别为 28,614 和 29,999。几何反例成立，值得保留配对试验与有限宽度指标。[标量原型](probe.py) · [实际输出](evidence/probe.txt)
* **V1，2026-12-02 UTC。** 实现输入物理单位的测量 CLI、配对模拟、独立概率 oracle、CSV 数据与读图入口。`python -m unittest -v` 通过 8 个测试。`python horizon.py study --out evidence/full` 产生 1,188 行结果和 774 行配对表，主比较含 196,608 个配对，无 oracle 容差越界项。实际绘制并查看三联图，复查两个代表条件下逐观测端点。环境及整数计数见[结果清单](evidence/full/summary.json)。
