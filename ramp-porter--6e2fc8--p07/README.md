# 渐变迁印 · Ramp Porter

把 GIMP 的分段渐变移到 SVG 插画中，留下可编辑的色标、透明度和逐段校样。下面是《最后一班渡轮》的导出校样。上两行按相同位置取色，底部红色加深的位置接近设定的通道误差预算。

![《最后一班渡轮》的源色、导出色与误差条](evidence/proof-quayside.png)

## 一分钟走完一份渐变

需要 Python 3.9+，运行时仅用标准库。以下命令在本项目目录执行。输出目录的上一级须已存在，每次选一个新名字。

```bash
python3 ramp_porter.py examples/quayside.ggr ferry-export --error 1
```

打开 `ferry-export/gradient.svg`，会看到从港蓝、青绿、金色到夕照和暮紫的色带。将文件中的 `<linearGradient id="ramp">…</linearGradient>` 放入插画的 `<defs>`，在形状上使用 `fill="url(#ramp)"`。默认沿形状外接框从左至右着色，缩放形状时一起缩放。保留导出里的坐标变换。与既有的 `ramp` 命名冲突时，把定义和引用同时改名。

- `proof.svg` 按行对应同一取色轴的源模型、重读 SVG 色标，以及按预算显色的误差。棋盘用于观察透明部分。上图是该校样实际经 Inkscape 输出的 PNG。[示例校样](examples/quayside/proof.svg)
- `stops.csv` 提供有序位置和 RGBA，数值单位为 0 到 1。同一位置出现两行表示硬边，后一行控制边界上的取色。[示例色标](examples/quayside/stops.csv)
- `audit.json` 给出输入和 SVG 的 SHA-256、采用的颜色上下文、预算、最大采样误差、所在段和坐标。示例得到 78 个色标，最大误差 0.816085 个 8 位通道单位。[示例报告](examples/quayside/audit.json)

使用自己的作品时，可在 GIMP 的「渐变」面板对条目使用「在文件管理器中显示」，取得个人资源文件夹里的 GGR。如果有前景或背景动态端点，传入创作时的工具箱颜色。引号会保护颜色值开头的井号。[GIMP 渐变面板](https://docs.gimp.org/3.0/en/gimp-gradient-dialog.html)

```bash
python3 ramp_porter.py examples/tidal-ink.ggr tide-export --fg '#075985' --bg '#e7ad62'
```

《潮墨》从透明前景过渡到实色背景，中段换为实色前景，末端落到透明背景。改变这两个参数再运行，即可输出另一组固定色标。缺少必需的颜色会报告对应段和参数。超过停止数量可增加 `--max-stops`，或放宽 `--error`。输入不完整、段有空隙或超出预算时不会产生半份成果。已有成品目录会受到保护。[《潮墨》校样](examples/tidal-ink/proof.svg)

## 颜色与误差怎样计算

GGR 含位置、中点、两端 RGBA、六种段曲线与三种着色模式。程序识别线性、幂曲线、正弦、球面递增、球面递减和阶跃。RGB 段采用感知 sRGB。HSV 段按给定方向走色相环，起止色相相同可产生完整一圈，饱和度、明度和 alpha 分别插值。动态端点的类型 1–4 会依次取前景、透明前景、背景、透明背景。

连续段从中点拆开，检查每个区间内部七处，与 SVG 色标之间的直线插值比较，误差较大时二分。阶跃和相邻段的断色写入同位置的两个色标。特意采用较大的 SVG 渐变坐标再等比缩放，以改善 Inkscape 渲染陡边时的位置精度。

审计重读实际序列化的 SVG，测试全轴 8193 个网格点、每个色标区间的 32 个位置，以及色标两侧相邻的浮点值。每点取 R、G、B、A 最大绝对差乘以 255。输入预算可设为 0.001 至 255。报告描述这些有限采样的最大值；区间内其他点、屏幕色彩管理、打印和光栅化各有独立误差。另附的 GIMP/Inkscape 对照执行真实渲染，量度 alpha 与在黑、白底合成后的可见误差。

支持 UTF-8 新旧 GGR 头、13 或 15 字段的段、连续覆盖整个单位区间的最多 4096 段，最多 65536 个 SVG 色标。单段宽度低于 1e-10 或连续曲线中点贴合端点时会清楚报错。GIMP 对退化中点有特殊约定，例如在左端单点和紧邻其右的区间可能取不同值，普通 SVG 右连续色标难以逐点表示这种边界。RGB 工作空间仅覆盖感知 sRGB，导出后端点使用固定颜色。无须安装 GIMP 或 Inkscape 才能转换。

## 工作流证据与参照

2026-12-01 实际查阅下列资料，并在 GNU/Linux 上操作 GIMP 3.0.4 批处理接口和 Inkscape 1.4 的 PNG 导出。直接可见的工作流是 GIMP 自动保存作者的 GGR，Krita 编辑分段渐变和 SVG 色标渐变时采用不同资源类型。由此推断，在两种表示间迁移配色的作者需要知道硬边、透明和色相路径是否改变。这个判断来自公开工作流、原生资源及实测，没有访谈或市场规模估计。

| 参照与访问方式 | 实际观察 | 本项目达到的能力与差距 |
| --- | --- | --- |
| GIMP 3 手册、3.0.4 取样源码、实际运行原生取色 | 编辑器提供段边界、中点、着色路径以及前景/背景依赖 | 六曲线、顺逆 HSV、五种端点类型均有实现。针对原生资源比较像素中心；退化段、Lab 与线性光 RGB 超出覆盖。 [手册](https://docs.gimp.org/3.0/en/gimp-gradient-dialog.html) · [取色算法](https://github.com/GNOME/gimp/blob/GIMP_3_0_4/app/core/gimpgradient.c) · [GGR 读入](https://github.com/GNOME/gimp/blob/GIMP_3_0_4/app/core/gimpgradient-load.c) |
| Krita 作者手册，查看渐变资源与两类编辑模型 | 分段资源可选择插值策略，SVG 色标资源可作矢量填充，透明前/背景有单独语义 | 可将指定上下文烘焙为普通 SVG 色标，生成误差定位图。没有在 Krita 内操作界面。 [Krita 渐变资源](https://docs.krita.org/en/reference_manual/resource_management/resource_gradients.html) |
| W3C SVG 2 规范，查看渐变停止点与透明度章节 | 重叠位置中后一色标控制该点，SVG 按直通颜色计算插值 | 保留断点的顺序和直通 RGBA，导出对象外接框线性渐变。没有实现放射几何或复杂绘图解析器。 [SVG 2 Paint Servers](https://www.w3.org/TR/SVG2/pservers.html#GradientStops) |
| Inkscape 1.4，实际打开导出文件并通过 CLI 写 PNG | 在 1000 像素测试中，数学等价的坐标表示能使锐边差两列 | 对照原生样本修正坐标，另外核验重开彩色、透明与硬边的 PNG。其他版本和设备未逐一测试。 [Inkscape 命令行](https://inkscape.org/doc/inkscape-man.html) |

## 复现

```bash
python3 -B -m unittest discover -s tests -v
python3 evidence/probe.py
```

附加实测依赖为 GIMP 3，带 python-fu-eval 的 `gimp-console`、Inkscape 1.4 和 Pillow。验证环境使用系统 `/usr/bin/python3` 3.13 与 Pillow 11.1.0，主程序也在 Python 3.12.14 运行。脚本建立隔离的临时 GIMP 用户资源文件夹，加载指定输入，以原生 GIMP 每列像素中心为参照，重开导出的 SVG 并从 Inkscape PNG 中取样。以下命令可独立执行。部分无显示器 GIMP 安装会报告 Script-Fu 插件的 GTK 警告，采样过程使用 Python 接口。

```bash
python3 -B evidence/native_check.py examples/quayside.ggr
python3 -B evidence/native_check.py tests/fog-into-blue.ggr
python3 -B evidence/native_check.py examples/tidal-ink.ggr --fg '#075985' --bg '#e7ad62'
python3 -B evidence/native_check.py /usr/share/gimp/3.0/gradients/Cold_Steel.ggr
python3 -B evidence/native_check.py /usr/share/gimp/3.0/gradients/Full_saturation_spectrum_CCW.ggr
python3 -B evidence/preset_sweep.py /usr/share/gimp/3.0/gradients
```

| 样本（每个 1000 列） | 源模型相对 GIMP | 重读色标相对 GIMP | Inkscape PNG 可见误差 |
| --- | ---: | ---: | ---: |
| 最后一班渡轮 | 0.000152 | 0.815557 | 2.168911 |
| 潮墨（指定前景与背景） | 0.000304 | 0.811522 | 2.146747 |
| GIMP Cold Steel | 0.000147 | 0.000147 | 1.425971 |
| GIMP Full Saturation Spectrum CCW | 0.000048 | 0.494068 | 1.904989 |
| 评审样本 Fog into blue | 0.000074 | 0.793849 | 1.797959 |

每个数值均为相应测量的最大误差，单位为 0–255 码值。原生验证脚本对三列分别设置 0.08、1.08 和 3 的退出阈值。原始输出和 SHA 可在 [evidence](evidence/) 查阅，源模型与实际渲染的差别见[迭代记录](ITERATIONS.md)。

## 归属

项目 `20261201-atlas-6e2fc8-P07`，类别 D，目录 `ramp-porter--6e2fc8--p07`，负责人 `/root/p07`。本目录原创 Python 实现、两份创作 GGR 以及由其生成的 SVG、CSV、PNG 以 [MIT 许可](LICENSE) 提供。Fog into blue 来自本批独立评审用例。GIMP 原生预设仅从操作者本地安装读取，保留其上游许可，仓库只记录它们的文件名、取样误差及摘要。
