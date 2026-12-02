# 液压试验台实测数据

Nikolai Helwig、Eliseo Pignanelli、Andreas Schütze，*Condition monitoring of hydraulic systems*，UCI Machine Learning Repository，2018，DOI 10.24432/C5CW21，CC BY 4.0。来源以相同的 60 秒负载循环重复实验。此处从原始传感器矩阵派生每循环一行 CSV，筛选原始 stable flag = 0，保留原始行号、四个工况标签，另计算泵泄漏二值标签。数据与演示评分均来自此试验。V0 的重复值探针和反馈示例为作者构造。[UCI 数据页与许可](https://archive.ics.uci.edu/dataset/447/condition+monitoring+of+hydraulic+systems) · [DOI](https://doi.org/10.24432/C5CW21) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

| 特征 | 来源与周期内运算 | 单位 |
|---|---|---|
| flow_mean、flow_span | FS1 的 600 个样本平均值、最大值减最小值 | L/min |
| pressure_mean、pressure_switch | PS2 的 6000 个样本平均值、首秒 100 个样本均值减全周期均值 | bar |
| motor_w | EPS1 的 6000 个样本均值 | W |
| oil_c | TS1 的 60 个样本均值 | °C |
| vibration | VS1 的 60 个样本均值 | mm/s |

数值格式保留八位小数。原表的 cooler、valve 以 % 表示，leakage 取 0、1、2，accumulator 以 bar 表示。这些工况字段及二值标签不进入特征。源文件给的是顺序索引，未提供日历时间戳。

## 从发布者的原始文件重建

```sh
mkdir -p work
curl -fL 'https://archive.ics.uci.edu/static/public/447/condition+monitoring+of+hydraulic+systems.zip' -o work/uci.zip
python prepare.py work/uci.zip work/cycles.csv
cmp data/cycles.csv work/cycles.csv
```

已实际下载并转换 2,205 个周期。原始 ZIP SHA-256 为 `24128aad2ee45eea7e6b63ebbd9992cdf25d0483a2cebefbfc13bc69079af1f2`，稳定循环表 SHA-256 为 `8e4b0b2aa2cc52ae8ee9c4f86c17f5d1f7fd9d2c4689153df5da84cd64e0b9b7`。原压缩文件约 74 MiB，离线运行使用随附的派生表。训练依赖 scikit-learn（BSD-3-Clause），文档参照 H2O-3、isotree，未复制其代码。
