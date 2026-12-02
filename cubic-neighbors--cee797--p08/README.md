# 双相钢邻点取向差

对方格 EBSD 扫描逐像素计算局部平均取向差（KAM）。在同一输出行里读到角度、参与均值的邻点数和各类剔除数。可按像素坐标查回四条边。

## 运行

需要 Python 3.10 或以上版本。命令在本项目目录内运行，主程序只用标准库。

```sh
python kam.py inspect data/sdss.ang --at 5 0 --threshold 5
python kam.py map data/sdss.ang --threshold 5 --at 5 0 --at 0 0 --at 55 42 --out steel-result
python -m unittest -v
```

`--at` 使用从零起算的列、行，原点为最小 x、y；列向 x 增大，行向 y 增大。PGM 将第零行放在最上方。图像行号与试样放置方向的关系由采集系统决定。角阈值用度，默认 5°，含端点。可在 map 命令中重复指定像素。输出目录应为新目录。

## 实测样例

样例含 117 列、100 行，步长为 1.5 µm。相 1 为奥氏体，相 2 为铁素体。首行的像素 (5,0) 与右邻在忽略晶体对称性时相差 89.921938°，立方约化后仅为 0.266087°。该点的左、右、下三边共同给出 KAM 0.314851°。左上角 (0,0) 的右邻跨相，两个方向越界，仅下邻参与，KAM 为 0.245677°。

在 5° 下，全图 46,800 个方向中，40,970 个入选，434 个越界，3,736 个跨相，1,660 个超阈值。10 个像素没有可用邻居。每条内部边会从两端分别计数。

|随附输出|内容|
|---|---|
|[points.csv](examples/steel-5deg/points.csv)|逐像素的原始坐标、相号、索引状态、KAM 与六类方向计数（有效及五类剔除）|
|[kam.pgm](examples/steel-5deg/kam.pgm)|二进制灰度图。0 表示缺失，1 表示 0°，255 表示阈值，按线性比例取整。阈值 0° 时所有有效点为 1|
|[audit.json](examples/steel-5deg/audit.json)|三个选定像素的四条边，含邻点坐标、相号、原因及同相边的角度|
|[summary.json](examples/steel-5deg/summary.json)|源文件 SHA-256、网格、材料名、阈值、方向总账与有效邻点数直方图|

## 计算与输入边界

1. 输入为 UTF-8 ANG，标准列顺序为 φ1、Φ、φ2、x、y、图样质量、置信指标、相号，可跟扩展列。前三列为 Bunge 弧度。索引相需在相表声明 ANG 对称码 43（正旋转群 432）。相号 0、−1 或第七列为 −1 的像素视作未索引。对其他厂商的缺失码，需在导入前转换。
2. 校验 SqrGrid、相等正步长、奇偶行宽度、行数和坐标。以坐标重建像素，即使记录打乱也保持空间关系。偏差最多允许万分之一步长；重复、缺行或不符合方格的坐标会报错。
3. 将被动 ZXZ 的实验室到晶体取向写成单位四元数，取相对旋转 b·a⁻¹。两侧同群对称操作的迹可循环移位，搜索 24 个立方正旋转即可；四元数 q 和 −q 代表同一旋转。用最短弦长 d 计算 4 asin(d/2)，保留小角精度。
4. 邻点按左、右、上、下访问。依次判定越界、中心未索引、邻点未索引、跨相和角度超限。阈值比较有 1e−10° 的浮点容差。取保留边夹角的算术平均。没有保留边时 JSON 为 null，CSV 为空格位（两个连续分隔符）。
5. 本工具限定直接接触的四个同相邻居，支持等距方格和 432 群。没有先做晶粒分割，阈值不能确定晶界的位置。与其他软件比较时须对齐步长、核、晶界过滤和降噪设置。[MTEX KAM 方法](https://mtex-toolbox.github.io/EBSDKAM.html)

## 复验和来源

[迭代记录](ITERATIONS.md) 列出原始验证输出和可重复命令。[3×3 合成图](examples/check.ang) 覆盖 90° 等价、1° 微转、孤立、跨相和两种无索引标记。常规测试会逐条复验冻结的 202 对 orix 基准值。

Jarle Hjelen（挪威科技大学）采集了双相不锈钢 EBSD 数据。ANG 文件标注操作员 Håkon Wiik Ånes，字典索引使用 EMsoft。orix-data 以 CC BY 4.0 发布数据。项目将 ANG 原样更名为 data/sdss.ang。样例 CSV、JSON、PGM 和实测角度表均由本项目处理该 ANG 得到，沿用署名与许可。算法代码、测试、合成样本和说明为本项目原创。[orix 数据说明](https://orix.readthedocs.io/en/stable/reference/generated/orix.data.sdss_ferrite_austenite.html) · [上游数据与许可](https://github.com/pyxem/orix-data/tree/main/sdss_ferrite_austenite) · [随附许可全文](data/LICENSE)
