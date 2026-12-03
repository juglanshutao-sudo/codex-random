# Zone plate focus · 菲涅耳波带片轴向实验

保持同一块波带片，从中心向外切换各环，观察不同波长在轴上的相长与相消。默认 16 区片只开放奇数区，100 mm 面的强度为入射光的 256 倍。关闭第 5 区，读数降到 196。改用 665 nm 光后，在 80 mm 可恢复 196；原 100 mm 面不再对准。

## V3 · 可体验的球面传播对照

启动下方本地网页，点 **Load high-angle comparison**。蓝实线为近轴 Fresnel，紫虚线为第一类 Rayleigh–Sommerfeld (RS1)。固定 32 区片时，0.16 mm 面分别得到 1024 和 87.351；在 401 个等距点上，两条曲线的最亮位置分别是 0.16 和 0.1486 mm。默认 16 区片的 100 mm 面则为 256 和 255.9898。打开 **Fit intensity scale** 可查看弱光局部变化。页首保留上一次有效的探测强度。

```bash
node cli.mjs examples/spherical32.json > /tmp/zone-plate-models.json
node tests/review.mjs
out=$(mktemp -d)
python3 study/compare_models.py "$out"
diff -u evidence/v3/paired-summary.json "$out/paired-summary.json"
diff -u evidence/v3/paired-scans.csv "$out/paired-scans.csv"
```

[桌面演示](evidence/v3/spherical-desktop.png) · [手机演示](evidence/v3/spherical-mobile.png) · [弱光修复](evidence/v3/weak-desktop.png) · [研究预案](study/v3-protocol.md) · [V2/V3 改动、复验和范围](study/v2-v3.md)

## 操作

在此目录运行以下命令，打开 <http://127.0.0.1:8303>。网页使用浏览器原生模块、Canvas 和系统字体，无构建或网络资源依赖。

```bash
python3 -m http.server 8303 --bind 127.0.0.1
```

点击第 5 个环号，用 Tab 和空格也可切换。修改 **Illumination** 和 **Probe plane** 后点 **Measure**，或点击曲线上某个距离更新探测面。展开 **Plate geometry & scan grid** 可改变设计波长、焦距、采样范围和掩膜；二进制串长度即区数。下方列出 Fresnel 单环复振幅、局部极大和相位诊断，可导出两种模型的 CSV。全暗及等强采样平台显示 Flat grid。平台/并列容差为该扫描最大照度乘以 64 倍二进制浮点机器 epsilon。

[桌面截图](evidence/v1/desktop.png) · [窄屏截图](evidence/v1/mobile.png) · [默认输入](examples/odd16.json) · [十组实验原始扫描](evidence/v1/scans.csv)

## 独立复现

Node.js 20+、Python 3.10+，数值部分只需标准库。实际测试为 Node 24.22.3、Python 3.12.14。以下命令从项目目录运行。CLI 输出完整输入、半径、逐环复振幅、探测面、对准面、扫描以及峰值；错误输入退出码为 2。

```bash
node cli.mjs examples/odd16.json > /tmp/zone16-response.json
python3 v0/quadrature.py --mask 1010101010101010 --z-mm 100
node tests/limits.mjs
out=$(mktemp -d)
python3 study/reproduce.py "$out"
diff -u evidence/v1/scans.csv "$out/scans.csv"
diff -u evidence/v1/summary.json "$out/summary.json"
diff -u evidence/v1/quadrature.csv "$out/quadrature.csv"
```

浏览器验证另外需要 Python 包 playwright 和 Chromium。可使用系统 Chromium，或用 `python3 -m playwright install chromium` 安装兼容版本。脚本启动随机端口的本地静态服务器，实操后截图，并检验键盘、错误恢复和下载。

```bash
python3 -m pip install playwright
python3 tests/browser.py "$(mktemp -d)"
```

## 模型、输入和读数

输入设计波长与照明波长 100–2000 nm，焦距、探测与扫描距离 0.1–2000 mm，1–128 个区、2–4097 个等距样本。实体边界满足 `r_n²=n λ_design f`。设 `q=(λ_design/λ_probe)(f/z)`，去掉所有环相同的传播载波，开放环 n 的二维菲涅耳积分为

```text
A_n = exp[iπq(n−1)] − exp[iπqn]
    = −2i exp[iπq(n−½)] sin(πq/2)
I / I_incident = |Σ A_n|²
```

用弦长形式和精确半整数三角值保留弱振幅及对准面消光。各次曲线采用一致的区数参考纵轴，并直接给出相对于入射强度的数值。固定板的一阶对准距离为 `f λ_design/λ_probe`；吃掉某些环后这里仍是几何参照。另列出实际扫描网格上最高的点，可有并列或边界最高。相邻采样的外边缘相位变化超过 π/2 会告警；这是一项充分保守的分辨率检查。

共同条件为均匀、相干、单色平面波及薄二元振幅片。Fresnel 模型使用近轴传播；RS1 保留球面光程和倾斜因子。边缘相位误差来自对比球面光程增量与二次近似，在扫描起点与探测面中取较近距离，对整个实体片估计。另单列一阶对准面上的误差，超过 π/8 会提示。轴上强度为一点的照度比；本实验没有积分横向焦斑功率、偏振、厚度、吸收或制作误差。没有实物标定或实验室测量。

## 证据与边界

事前的[假设、反驳阈值与基线](study/protocol.md)及[四种视觉方向](study/design.md)保留在研究目录。[V0/V1 阶段记录](study/stages.md)列出分别实测的命令与结果。[结果摘要](evidence/v1/summary.json)存有全部参数，[独立复振幅对照](evidence/v1/quadrature.csv)提供各测点数值。64 区片的粗扫描只捕获 34.784，细扫捕获 4096；说明在此固定范围和掩膜下仅凭四个采样点会错过焦点。

## 参照与来源

2026-12-02 实读以下资料。以原理和公开的公式为参照，独立实现全部计算、界面与图形。所有数据和截图均由本目录脚本产生；无转载论文图片、源代码、字体或测量数据。

|参照|读到的内容|本实验借鉴与范围|
|---|---|---|
|[Kirz 与 Attwood，LBNL X-Ray Data Booklet §4.4](https://xdb.lbl.gov/Section4/Sec_4-4.html)|图 4-8 说明相邻半波光程及交替遮挡，正文讨论带宽、阶次与积分效率。|固定设计边界再换光源；轴向一点的强度无法推知其报告的一级总效率。|
|[University of Tennessee，Physics 421 Fresnel zone plate](https://labs.phys.utk.edu/mbreinig/phys421/modules/m9/zone.html)|有限共轭几何给出相邻环等面积与相反相位，焦距由第一环平方半径及照明波长决定。|取平面入射极限，构造全透相消与色散反例；两种模型均假设正入射平面波。|
|[Cao 与 Jahns，JOSA A 21, 561–571 (2004)](https://opg.optica.org/josaa/abstract.cfm?uri=josaa-21-4-561)|公开摘要基于 Rayleigh–Sommerfeld 逐环推导并线性叠加，用于分析焦斑与阶次。阅读范围为摘要与书目信息。|逐环保留复数贡献；V1 仅近轴，缺少大角度下的定量模型对照。|

视觉参考为 [Codex Designer 固定提交](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)。此目录归属于本批仓库，适用仓库的许可条款。

[独立评审和终验记录](REVIEW.md)
