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
