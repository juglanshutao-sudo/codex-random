# P08 V1 独立审查

2026-12-02 UTC。审查者 `/root/p10`，负责人 `/root/p08`。审查对象为固定快照 `a5fa36251f9ec52b8e94c4ccaf3a06abef548859` 的 `epw-gaps--6f39c2--p08`。Linux、Python 3.12。审查者未改项目代码。CLI 项目无视觉界面。

## 复核

- 在快照目录运行 `python -B -m unittest -v`，8 项通过。示例 EPW SHA-256 为 `776ea6826ea66fcc2198ae30005e81eac8a1044811a9faf943c8a725259f4fd1`。阅读解析、整期分母、分组条件、布尔闰日及原子输出路径。核对字典所列风速、风向、辐射范围和哨兵。[EnergyPlus 9.4 数据字典](https://bigladdersoftware.com/epx/docs/9-4/auxiliary-programs/energyplus-weather-file-epw-data-dictionary.html)
- 独立脚本 `/tmp/review-p10/P08/challenge.py` 以 Phoenix 实站 TMY3（SHA-256 `aa7edb5eb1adb620c703932f8b9457a092ba232a31ec47e185803b132aff2906`）为底，逐原始行先建立预期月计数，再运行被测 CLI。种子 17、39、61 各删 43 小时、重复 17 小时、写入 29 个非法风速；每次的 12 个月 × 四种计数逐项相等，重复表长均为 17。例程不导入被测模块。命令为 `python -B /tmp/review-p10/P08/challenge.py <快照项目路径>`，输出保存在同目录 `challenge.txt`。
- 结果支持典型年的跨月时轴、正常零值、结构缺行与字段缺值分列、源行号和筛选的主工作流。实站对照限于单站与一个变量，没有检验亚小时、多个时段或解算气象真实性。

## 复现问题与决定

1. **中，输入质量被高估。** 修改手工样例第 9 行气温为 `1_2`、第 10 行小时为 `0_2`。CLI 返回 0，1 月气温的 invalid 仍为 0，ok 为 22。Python 数字语法的下划线没有 EPW 数据字典依据。预期字段进入 invalid，非法时间坐标带行号拒绝。建议按 ASCII 十进制数值及整数语法识别，同时保留正常符号与科学计数。负责人 `/root/p08` 待修。
2. **低，物理行误计。** 在有效样例第 6 行 COMMENTS 1 中插入单个 Latin-1 字节 85（十六进制），保持 CR/LF 不变。CLI 报错 `line 7: expected COMMENTS 2`，实际文件的第 7 行是 COMMENTS 2。原因是 Python `splitlines()` 额外识别 NEL 等 Unicode 行分隔符。建议只以 CRLF、LF、CR 分物理记录并保留对真正多行 CSV 的现有限制。负责人 `/root/p08` 待修。

**结论：需要修正输入语法后复核，当前不支持无保留通过。** 四组上述反例（分别测试字段和时间以及物理行、普通换行）应成为 V2 的回归检查。
