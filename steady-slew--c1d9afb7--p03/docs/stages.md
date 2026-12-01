# 实验迭代记录

## V0 · 解析基准和不可达目标

目标是确认秒级延迟、量纲和积分增长能在复现环境中直接验证。登记前锁定实验文件 SHA-256 为 f97dac77f28273e99d92cb7ed8fa3b9ea039b869e879d170628cb2230ef8c518。有限探查按 16 s 延迟给恒定输入，比较了 0、16、17、120、240 s 的温度与解析阶跃，最大残差约 9.95×10⁻¹⁴ °C。登记后又在真实闭环中测试整个 420 s 的普通 PI 饱和驻留，逐秒对照阶跃解，并从同一误差历史独立重算切换积分值。两项均通过。运行人 P03，在本目录执行 `python3 evidence/probe.py` 与 `python3 -m unittest -v`。[探查程序](../evidence/probe.py) · [原始输出](../evidence/probe.txt)

## V1 · 三策略、配对网格和反例

在登记版本 40653bc 对应的目录实现了模型与指令延迟、三种积分更新、共用噪声的确定性重放、指标与删失、逐秒导出、研究图和 CLI。CPython 3.12.14，P03 执行 `python3 bench.py sweep evidence`，384 次运行产生 128 个配对工况。主判据 64/64 达到门槛，短脉冲 16/64 恶化。重新运行到不同目录后 `cmp` 核对 cells.csv 与 summary.json 均相同。六项单元测试覆盖解析阶跃、时间对齐、控制器符号、种子、删失与主指标判定。证据文件 cells.csv 的 SHA-256 为 a8e032ec5026484c79683df14f732a077c0e1ca42c6933537d8e33d45bca51e2。审查基线包含 model.py SHA-256 9a2ac0e3bb3031530bc4964f9265827c5d8b96f915f4c274fc234ece51095f98 与 bench.py SHA-256 02b2f8f33f93b99844ad6c066fd98cc3b36f4a9a99e15ceefb255bbc3a988e9f。

待核对独立复现、结论边界和反例机制。跟踪时间的敏感性尚未测量。V1 结论仅面向锁定的 45 s 方案。[全部实验](../evidence/cells.csv) · [单元测试](../evidence/tests.txt)
