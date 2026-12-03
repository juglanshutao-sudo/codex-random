# 本批实证记录

运行环境 2026-12-02 UTC，Linux x86_64，Python 3.12.14（见 environment.txt）。运行位置为项目根。原始输入放在 examples/tr006 和 examples/demo；操作前先写 DESIGN.md 的固定取点及判定。

| 步骤 | 命令、结果或改动 |
|---|---|
| V0 单机制 | python scripts/extract_reference.py、python scripts/v0.py。数据提取器校验发行包原文件的固定 SHA-256。25 点正向插值达到预设阈值，中位 <2、P95 <4。与角点基线及 Sharma 第一组数值的输出见 [v0.txt](v0.txt)。 |
| V1 正常路径 | python ink.py separate --condition examples/tr006/condition.json --chart examples/tr006/patches.csv --art examples/demo/soundings.png --out examples/demo/separation。默认 160%、33 级。输出目录内有两个灰阶版和 Lab 色差、软样、掩码及报告。 |
| V1 校准格 | python ink.py chart --condition examples/tr006/condition.json --out examples/demo/chart。每轴 9 个真实灰级，25 格供拟合，56 格供留出。测试独立读回校准格的全部中心，比对表值。 |
| V1 反求对照 | python scripts/score_holdout.py。原始取点见 [heldout.csv](heldout.csv)，摘要见 [inverse-check.json](inverse-check.json)。基线与反求使用相同 sRGB 输入、打印候选及独立评分器。评分器包含公开留出格；这些格从未被喂给反求模型。 |
| V1 闭环 | python scripts/verify_export.py。读取两张最终 PNG，用独立的标量四角插值重建整张预测；再独立枚举检查最优误差掩码。结果见 [export-check.txt](export-check.txt)。通过图像查看器打开 proof.png 和 outside.png 核查浮标，超界底纸按报告阈值显示为白。 |
| V1 错误及回归 | python -m unittest discover -s tests -v。见 [test.txt](test.txt)。覆盖合成纸白/单墨/叠色、极性、0–200% 限制、域内、近色碎点与硬边、空读数、不完整网格、混批、拟合泄漏、重复测量、EXIF、无配置/无 DPI、不可覆盖原导出。 |
| 交付修整 | 将色差 TIFF 改成浮点无损 Deflate 压缩，保留数值与原图尺寸。表单记录校准格真实灰值对应的百分比。 |
| 待现场证实 | 未进行工作室孔版印刷、荧光目视比较、复印测色或仪器校准。公开表条件含参考墨色与纸，不含工作室实测墨序。实际获益与重复印样偏差须在同一工作室取得。 |

ΔE00 数值核对来源为 [Sharma、Wu、Dalal 的补充资料](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/)。合成白点检查、已知纸墨网格和相邻像素实验均在 tests/test_workflow.py，可检查人造输入的生成方式。
