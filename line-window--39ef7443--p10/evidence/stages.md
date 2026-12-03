# 开发与验证记录

负责人为本批次 P10。工作顺序为预先冻结 V0 的物理假设和失败标准，运行外部 oracle，写 V1 离线选道 CLI，再用真实 WCS 样本与反例验证。独立评审结果由评审者另行记录。

| 阶段 | 可运行入口 | 证据 |
| --- | --- | --- |
| V0 | `python evidence/probe.py`（Astropy 8.0.3 / NumPy 2.5.5） | [预设判据](V0.md)、[外部原始数值](v0-oracle.json)。探查证实同一速度区间在三种约定下分别横跨不同频率道 |
| V1 | `python line_window.py examples/3c353.json`，`python -B -m unittest -v`（Python 3.12.14） | [实际测试输出](v1-tests.txt)、[两组真实坐标示例](../examples/)、[巡天样本观测值](hi4pi-sightline.txt)。10 个测试方法覆盖外部真值、端点、顺序、无交/截断、单位、定义域、小数道界和失败退出 |

V0 原始探查可选安装 `python -m pip install astropy==8.0.3 numpy==2.5.5`。常规测试直接使用保存的独立真值，不需该包。机器输出的 JSON 包含所有命中/未命中通道。V1 由 JSON 输入道界；读取通用 FITS WCS 或依据星历转换参考系均超出当前接口。

### V2 独立评审后的修正

[外审](../docs/reviews/practical-v1.md)检出的窄道相邻边界在双精度下相同，嵌套 frame 重复时后一项会遮住前一项。现用原始十进制数值令牌导出 JSON，逐对象拒绝重复字段及非常规数值。复跑同一份外审脚本，1 GHz 周围的两个 10⁻¹⁰ Hz 宽通道可重建，10⁻²⁰ 的份额差可辨，重复 frame 退出 2。原 JSON 数字类型保持兼容。[复跑记录](v2-probe.txt) · [13 项测试](v2-tests.txt)
