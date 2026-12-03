# 迭代记录

## V0 · 旋转约定是否正确

从已下载的原始 ANG 读出弧度，构造被动 Bunge 取向与 24 个立方正旋转。用 orix 0.15.0 的 Orientation.from_euler 和 angle_with 独立计算同一组点对，记录身份点、首行选定边、每隔 107 个像素的同相水平和竖直边。相同输入另外在 orix 的恒等对称群下计算直接夹角。比较针对每对角度，包含可跨越立方基本区边缘的实例。

[原始 202 对 CSV](evidence/v0-orix.csv) 保留索引、相号、无对称基线、orix 和本项目的角度、绝对差。[运行记录](evidence/v0-orix.txt) 中最大误差为 5.73e−11° 以下。真实边 5 → 6 的原始夹角约 89.92°，对称约化后约 0.266°。该轮检验了旋转，尚未生成整图或排除清单。[orix 取向差文档](https://orix.readthedocs.io/en/stable/reference/generated/orix.quaternion.Misorientation.html)

可选的独立复算环境（主程序及回归测试无需安装 orix）：

```sh
python -m venv .venv
.venv/bin/python -m pip install orix==0.15.0
.venv/bin/python verify_orix.py oracle-recomputed.csv
```

## V1 · 空间结果与逐边复查

增加相表和坐标校验、四向账目、阈值和 CSV/PGM 导出，提供 inspect 与 map 两个入口。用实测 11,700 点实际跑图并取三处审计，方向计数合计 46,800。[实测 CLI 输出](evidence/v1-cli.json) 与 [完整结果](examples/steel-5deg/) 对应。合成图左上点的入选角度为 0° 与 1°，在闭阈值 1° 时均值为 0.5°。[合成图 CLI 输出](evidence/v1-synthetic.json)

六项测试覆盖已冻独立基准、全群等价与符号、极小角、阈值端点、六类边、PGM 缺失掩码、乱序坐标、非法网格与输入、已有目录保护。[运行记录](evidence/v1-tests.txt)

本轮只检验单一对称群与一份实测材料。202 对是抽样；KAM 也受扫描噪声、步长等影响。等待独立评审反馈。

## V2 · 阻止冲突元数据生成有效图

独立报告提供了相内 SYMMETRY、全局 GRID 与 XSTEP 三种反例。用 test_headers.py 先在 V1 实际执行三个 map 命令，均以 0 退出并生成结果目录。V2 按“全局或相号 + 字段”保存第一次声明和行号，对比后续声明。数字的等值表示允许重复，不同相段保留自己的字段。[修前输出](evidence/v2-before.txt)

对完全相同的三个输入重新执行，均以 2 退出，报错提供两处行号、字段名、值和作用域，无结果目录残留。回归包含两个相段和 1.0/1 的等值步长。8 项测试通过。可运行 `python -B test_headers.py` 查看三种失败的原始 stderr。仍只解释 README 列出的 ANG 字段。[修后输出](evidence/v2-after.txt) · [测试结果](evidence/v2-tests.txt)

## V3 · 同一像素、两种角阈值的配对比较

MTEX KAM 教程说明改变阈值与核会改变材料统计。保留同一试样、有效点、对称群、四邻域及无预处理条件，为每个像素对照两个角阈值，同时保留新增边的方向、角度、支持点数和 KAM，按相号及是否接触另一相分组。只在两阈值都有均值的像素上计算配对差，单列首次可估计与仍不可估计的点。[示例成品](examples/threshold-comparison.png) · [命令输出](evidence/v3-comparison.json)

双相钢在 1° 和 5° 下分别有 11,675 和 11,690 个可估计像素，290 个位置增加有效邻点。用 SciPy Rotation 的被动 ZXZ、O 群和矩阵网格切片重新读取原始 ANG，并计算 21,315 条同相无向边。对两个阈值共 23,400 个像素结果逐项核对支持点数、缺失位置和角度，KAM 最大绝对误差 7.47e−14°。检查了所有新增方向的名称和角值，最大误差 6.78e−14°。同时复验输入 SHA-256、实测坐标、相接触分类和冻结的 202 对 orix 角值。全量 SciPy 检查命令为 `python -B verify_compare.py`，需要安装 SciPy 与 NumPy。[独立库对照数值](evidence/v3-reference.json)

执行 README 的 5° map 命令，四件产物与 V1 冻结版本逐字节相同。最终 10 项回归通过。真实样本限于这一张等距方格图，两阈值的比较没有做同相晶界分割，不能给出应变估计。待原独立评审人复验。[冻结基线核对](evidence/v3-baseline.txt) · [最终回归](evidence/v3-tests.txt)
