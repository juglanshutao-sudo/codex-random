# 同色异谱灯箱 · Metamer Lamp

同一对合成样片，在 D65 日光下读出相同的 XYZ，在 A 钨丝灯下呈现不同颜色。打开默认实验，点击 **A 钨丝灯**，两片色差从 0.00 变为 **25.18 ΔE*76**。谱线保留原样，因为换灯只改变入射光。面向颜色科学学习者与配色教学，支持离线演示和导出复算。

![默认样片换到 A 光源后的实测桌面界面](evidence/desktop.png)

## 启动与操作

在本目录运行。需要 Python 3 及支持 ES 模块、ResizeObserver 的现代浏览器。

```sh
python -m http.server 8014 --bind 127.0.0.1
```

打开 <http://127.0.0.1:8014/>。服务器只需提供静态文件，运行时使用随附数据，无须账户。双击 HTML 时浏览器的模块、数据加载规则可能阻止启动。

1. 默认组为中性 48%、参考 D65。点 A，或拖动观测光源滑杆连续配光；回到 D65 时数值恢复匹配。
2. 调整目标反射率或更换参考光。改参考光将重新制片并切回新参考光。**换一对光谱**生成另一组确定性样片。目标 0% 与 100% 可检验可行空间退化。
3. 对照图中实线和虚线。点击或拖动图上的波长位置，或用“波长探针”的左右方向键查该处的两个反射率。右侧表格给出样片的 XYZ 和 Lab。
4. 在“光谱分析”中选择**换灯贡献**，用 X、Y、Z 选项分别检查六个波段如何改变两片的三刺激差。默认样片从 D65 切至 A 时，620–699 nm 对 ΔX 的改变量为 +10.046，其他波段部分抵消，合计 +9.400。可打开[贡献分析示例](evidence/demo-contributions.json)复现这一视图。
5. 取消“屏幕预览适应当前白点”可查看直接映射到固定 D65 sRGB 显示器的效果。界面列出超出色域的样片，色差使用完整 XYZ/Lab 计算。
6. **保存实验**存储实际的两条反射率、生成设置、照明、探针、贡献视图及显示设置。**打开实验**会检查网格、数值范围与中性匹配约束，完整通过后才替换画面。可直接打开随附的[换光示例](evidence/default-experiment.json)或[反向匹配示例](evidence/demo-reopen.json)。
7. **导出光谱 CSV**包含全部 471 行、两片反射率、观察函数、标准与当前光源功率，每波长的参考与观测光 ΔX/Y/Z 贡献，以及数据署名。实际导出的[默认样片表](evidence/demo-spectra.csv)可交给学生独立积分。

## 数值方法与适用范围

每个波长上的三刺激权重为 k·S(λ)·[x̄,ȳ,z̄]，其中 k = 100 / Σ S(λ)ȳ(λ)。两端光源均使用 CIE 发布的相对功率，按 A 的百分比线性混合，然后重新归一化。用等间距 1 nm 的矩形求和。样片为均匀、非荧光、理想漫反射材料，目标是光谱平坦的中性体。

对参考光权重矩阵的三行进行正交化，从平滑试探曲线中减去其行空间投影，得到方向 d。以选定目标 r 为中心，缩放成 r ± d；缩放幅度由 min(r,1−r) 和 d 的最大绝对值控制。每个组号考察 24 个确定性候选，取另一端光源下 ΔE*76 最大者。该过程在候选集内选优，真实颜料的制造可行性和全局最大色差均超出模型范围。

Lab 的白点来自当前光源下的理想白漫反射体。默认执行 Bradford 适应到 D65；固定白点模式直接将 XYZ 转到 sRGB。以全精度线性分量判断越界（1e−6 数值容差），裁剪后编码到 8 位 sRGB。屏幕读数受实际显示器与观看环境影响。CIE76 是一种距离度量，不能由本实验量化特定人的可见阈值。采用 1931 2° 标准观察者，不含视场变化、镜面、纹理或荧光。

对于某一光源和一个波段，ΔX 的带符号贡献等于 Σ k·S(λ)·x̄(λ)·(R₁(λ)−R₂(λ))，Y、Z 同理。CSV 的 dX_ref、dY_ref、dZ_ref 是参考光下的逐纳米项，dX_view、dY_view、dZ_view 是观测光下的逐纳米项。六个波段覆盖全部波长，区间互斥。各波段的观测贡献减参考贡献相加，等于两光源下样片 XYZ 差的改变量。ΔE 包含非线性 Lab 变换，按波段分解仅对 XYZ 坐标成立。

主色差仪把 ΔE*76 ≤ 10⁻⁶ 标为数值匹配；高于此容差且小于 0.01 的值显示三位有效数字。两片输出同一 8 位 sRGB 时，屏幕说明会给出共同的十六进制色值。

## 需求与三个参照

| 参照 | 产品选择与边界 |
|---|---|
| [Konica Minolta 目视评价操作指南，第 3 页](https://sensing.konicaminolta.asia/wp-content/uploads/2017/08/Best-Practices-For-Performing-Visual-Color-Evaluation.pdf) | 指南让操作者在灯箱中把一对样片由 D65 换至 A 并检查失配。这构成本工具的核心教学任务。现实中的观察距离、环境和设备校验由真实实验室控制。 |
| [BabelColor CT&A Metamerism Index 工具](https://babelcolor.com/cta_metamerism_index.htm) | 对照其虚拟灯箱与跨光源样片比较，本项目把数值匹配的样片生成器、可交互曲线与原始导出放在一个教学工作台中。CT&A 另有实测光谱和多种专业指数。 |
| [Colour 的光谱积分 API](https://colour.readthedocs.io/en/v0.4.6/generated/colour.colorimetry.sd_to_XYZ_integration.html) | 采用相同类别的显式光源、观察函数、反射率输入，固定原始数据网格，并提供 Python 独立积分核查。Colour 支持更广的观察条件与数据格式。 |

以上比较依据公开指南和产品/API 资料；对照范围包含公开工作流和数据定义。数据 DOI、署名与发行许可见 [data/README.md](data/README.md)。原创应用、测试与文档使用 [MIT](LICENSE)。界面中的观察舱、样片及谱线均为本地代码绘制。

## 验证与阶段

在项目根目录依次运行。V0 需要 Node.js 18+；独立重算只用 Python 标准库；浏览器检查使用 Python Playwright 和系统 Chromium（测试文件的 executable_path 可按安装位置调整）。

```sh
node tests/v0.mjs
python tests/independent.py
python tests/browser.py
```

| 阶段 | 目标、改动与运行结果 | 证据及余项 |
|---|---|---|
| V0 | [事前判据](evidence/design.md)锁定界限和检验方式。下载、验签三个 CIE 原表。对两灯、8 个目标、3 个组号共 48 组检查有界性、中性匹配与端点；两片参考光 XYZ 最大绝对差 1.85×10⁻¹³。Python 独立重算默认组 ΔE*76 为 5.98×10⁻¹⁴ 和 25.18264581049228，并核查两标准白点色度。 | [全部试次](evidence/v0.json) · [独立重算](evidence/independent.json)。观察者和材质范围见上。 |
| V1 | 完成制片、换灯、谱线探针、XYZ/Lab、色域提示、导出和文件重开。Chromium 在 1440×1000 和 390×844 两个视口实际操作。导出 471 行 CSV，回积与表格三位小数相符；恢复 A 参考样片、探针与预览设置，4 类不合格输入未覆盖当前实验。另测键盘、触摸和越界提示。 | [浏览器记录](evidence/browser.json) · [匹配画面](evidence/desktop-match.png) · [手机画面](evidence/mobile.png) · [手机探针](evidence/mobile-spectrum.png)。独立报告记录了 V1 的显示精度问题。 |
| V2 | [独立评审](reviews/review_systems.md)指出，中性 99%、1% A 时主读数舍入成 0.00，手机补图缺少探针数字。按原步骤复验，修订后显示 0.00371、数值有差异，两片屏幕近似均为 #FEFEFE；D65 真匹配、A 明显失配也分别复验。手机补图可读 506 nm 及两个反射率。 | [V2 运行记录](evidence/v2-regression.json) · [微小差异](evidence/tiny-difference.png) · [手机探针](evidence/mobile-spectrum.png)。色差容差与屏幕量化在文中明示。 |
| V3 | 为补足换灯后固定反射曲线不能解释 XYZ 差异的教学缺口，增加六段带符号贡献、X/Y/Z 选择和逐纳米 CSV 列。按浏览器导出数据独立计算每波长贡献及三组分的全部 18 个波段。18 行参考值、当前值、变化量与表格均在 0.000501 以内，三个总变化与原积分的 XYZ 差在 10⁻⁹ 以内。实际恢复包含 X 贡献视图的 JSON，并用 390px 触摸切到 Y；D65/A 切换前后反射率曲线路径一致。 | [桌面贡献](evidence/desktop-contributions.png) · [手机贡献](evidence/mobile-contributions.png) · [分段原始数值与操作记录](evidence/browser.json)。实测使用桌面 Chromium 和手机尺寸触摸模拟；未进行校准物理灯箱或实体手机测量。 |

设计选择见[四个方向及取舍](evidence/design.md)。演示源在 index.html、style.css、src/app.mjs，模型与可移植文件格式在 src/color.mjs。

[最终独立复验与首轮问题记录](reviews/README.md)
