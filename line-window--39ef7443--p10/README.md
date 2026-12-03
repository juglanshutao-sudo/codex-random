# 谱线窗界 · Line Window

给射电光谱的速度选窗算出每一道实际覆盖的频率比例。用同一组速度数值比较三种 Doppler 约定，或比较同一约定下的多个窗口。安装 Python 3.10+ 即可离线运行。

```sh
python line_window.py examples/3c353-fits.json
python line_window.py examples/hi4pi-fits.json
python line_window.py examples/3c353.json --json > /tmp/line-window-result.json
python -B -m unittest -v
```

**从 3C353 看差别。** VLA 的 3C353 频率轴来自已发表的天文 WCS 示例。我们沿原始 63 道的真实边界组成 19 个不等宽的展示道，按降频输出。把 8950–9070 km/s 解释为射电速度，第 11 道完整入窗，第 10 道入窗 30.4664%。若采用光学速度，第 6 道完整入窗，第 10 道完全落在窗外。第 7 道有 32.8560% 落在光学窗内，40.2122% 落在相对论窗内。这里的速度范围是演示选择。见 [终端输出](examples/3c353.txt) 与 [全道 JSON](examples/3c353-report.json)。

**从 HI4PI 看小差别。** 在 HI4PI 的 C14 巡天数据上用 −8 至 +12 km/s 选窗。连续七道完整入窗，两端分别部分入窗。三种约定在红端只相差几 Hz，输出保留这个差别。程序给出的道号 6 对应原 FITS 谱轴的一基道号 222。可离线查看 [结果](examples/hi4pi.txt) 和 [同方向 19 个巡天通道的实测亮温](evidence/hi4pi-sightline.txt)。

## 从 FITS 主谱轴选道

随附的两个 `.hdr` 是从科学资料转录的最少主 WCS 数值卡，可离线体验。持有原始文件时，用 `--fits` 将同一选窗应用于二进制 FITS 主头或 ASCII 头表。读取器只需要主头块，不加载天区像素。每个命中道都列出 `native_channels_1_based`（首尾均含）；输入方向反转或合并不同数量的原通道后，仍可定位原数据。机器报告还带文件名、头指纹、指纹覆盖范围、主 WCS、谱轴编号和线性坐标卡。头指纹可核对坐标定义，整文件身份另见来源复核记录。

```sh
python line_window.py examples/hi4pi-fits.json --fits reduced_TAN_C14.fits --json
python line_window.py examples/3c353-fits.json --fits greisen2006.hdr
```

配置示例见 [HI4PI 原道片段](examples/hi4pi-fits.json) 和 [VLA 不等宽分组](examples/3c353-fits.json)。`fits.channels: [216,234]` 选择原一基第 216 至 234 道；写作 `[234,216]` 可倒序。按组取道时用 `fits.edge_indices` 传入严格单调的**零基边界**，其中 0 为原道 1 的左像素界。连续边界 36、33 对应一基原道 34–36。两种选择写法择一；均省略时读取整条谱轴，单次最多一百万个连续道。文件相对路径以配置所在目录为准。

主坐标解须显式给出可分离的线性 FREQ（Hz/kHz/MHz/GHz）或 VRAD（m/s、km/s）、CRPIX、CRVAL、CDELT、静止频率及 SPECSYS。谱轴 PC 项只支持单位行列，CD 矩阵、非零 CROTA、非线性谱轴、坐标扭曲和扩展 HDU 均超出接口范围。二进制输入为未压缩的 FITS 主头，文本头列表须以 `.hdr` 命名。文件可以包含备选 WCS，工具只取无后缀的主解。报告中的频率均按原坐标系给出。[实际 FITS 导出示例](examples/hi4pi-fits-report.json)

## 导入自己的数据

复制示例 JSON，填写 `line` 与以 Hz 表示的正数 `rest_hz`，再填频率边界和窗口。N 个通道要提供 N+1 个正数边界，允许不等宽，允许整列降序。列表必须严格单调。支持 Hz、kHz、MHz、GHz。

```json
{
  "line": "H I 21 cm",
  "rest_hz": 1420405751.77,
  "axis": {"frame": "LSRK", "unit": "MHz", "edges": [1420.38, 1420.40, 1420.43]},
  "windows": [
    {"name": "science", "frame": "LSRK", "convention": "radio", "km_s": [-2, 4]}
  ]
}
```

`km_s` 必须从小到大。每个窗的名称须唯一。用正速度表示红移，约定和频率变换如下，β = v/c，c = 299792.458 km/s。

| convention | 频率 f / 静止频率 | 有效范围 |
| --- | --- | --- |
| radio | 1 − β | β < 1 |
| optical | 1 / (1 + β) | β > −1 |
| relativistic | √((1 − β)/(1 + β)) | −1 < β < 1 |

每道的分数等于交集频宽除以该道频宽。仅碰到端点的道权为 0。通道号从 0 开始并保留输入方向，输出的每对 Hz 边界均从低到高。`disputed` 或星号表示不同窗的份额有差异，包括都只占部分但份额不同的情形。每窗另列落在输入频带内的总频宽和窗口覆盖率。终端只显示至少一个窗命中的道，JSON 保留全道。终端文本四舍五入。JSON 保留计算所得十进制有效位并使用标准数字字段。要复算极窄通道，请在消费端使用十进制解析器，例如 Python 的 `json.loads(text, parse_float=Decimal)`。同一 JSON 对象内的重复键（包括嵌套参考系声明）会退出 2。

## 适用范围

轴和窗口都要来自同一参考系及同一观测速度基准。TOPOCENT 等依赖观测地、时刻和方向的坐标尤其需要先核对。程序检查 FITS 参考系名称匹配，无法根据名称确认观测条件。遇到异名或未知系即退出 2。选道依据几何频宽，不能单凭份额校正通道响应、估计线温或判断探测显著度。输入应是连续、无间隙的一组道界。核心以 64 位十进制有效数字计算，每个非零输入最多 28 位有效数字，十进数量级范围 −100 至 100。

## 资料与验证

[真实需求、参考工具及差距](research/sources.md) · [数据出处及恢复方法](examples/SOURCES.md) · [V0 冻结探查](evidence/V0.md) · [版本证据](evidence/stages.md)
