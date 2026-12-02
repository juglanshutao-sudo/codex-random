# 版本与实验证据

| 阶段 | 目标与实际改动 | 验证及剩余问题 |
| --- | --- | --- |
| V0 核心验证 | 实现一套 RK4 和一个有向 Hermite 计时函数，分别以常规角、指定余角、量化后同余角为起点。 | 主测点三个读数和停滞步已记录于 [V0 终端输出](../evidence/v0.txt)。完整网格、数据归因及反例当时尚待验证。 |
| V1 完整使用路径 | 提供自定义测点、注册扫描 CSV、解析真值、误差分项与窗内失败行，用同一轨迹生成两种事件读数。 | [演示](../evidence/demo.txt)和[252 条记录](../evidence/sweep.csv)。3 条轨迹到时限仍未过底，原因和参考值的独立验证留待深化。 |
| V3 范围深化（作者在独立审查前完成） | 从更新的舍入阈值推导初动步号，增加延长观测的反例实验；用直接求积分和完整振荡复核，编写一键重建与科学图。 | 40 个原窗可见步号和追加窗的 2 个步号都命中。第三个删失格点在原窗中已首动；延长后也观测到它过底。8 点直接求积与 AGM 的最大相对差低于 2.1×10⁻¹⁶。10 项[测试记录](../evidence/tests.txt)。 |
| V2 独立审查修正 | 作者交付独立审查版本。 | 独立审查及可能的修正由实际评审记录。 |

## 重建命令

在项目目录执行。每个数据表由单个独立命令生成，或通过 README 的 reproduce.py 一键生成。evidence/SHA256SUMS 对应本机结果。不同 libm、CPU 和 Python 版本可能造成少量末位差异；应优先核查相对误差、预测命中、条数和失败标签。

```sh
python3 -B saddle.py sweep
python3 -B diagnostics.py oracle
python3 -B diagnostics.py full
python3 -B diagnostics.py stall
python3 -B diagnostics.py extended
python3 -B -m unittest -v
python3 -B reproduce.py my-results
(cd my-results && sha256sum -c ../evidence/SHA256SUMS)
```

包含的图可直接查看。若需重新绘制，在安装 Matplotlib 的环境运行 `python3 -B figure.py`。本次使用 Python 3.12.14、Linux x86-64、glibc 2.41、Matplotlib 3.10.8，仅绘图使用非标准库。数据版本 1。冻结方案的 SHA-256 为 `02f21f9c368fbc40e0780a51b12d6d3f7fa8371a07a441576bcb859e660a15ea`。
