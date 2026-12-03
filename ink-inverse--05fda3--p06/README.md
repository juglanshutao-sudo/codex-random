# 纸样反求色版

输入同一纸墨条件的双色覆盖率色卡和一幅照片或图稿，生成两张可交工作室的灰阶 PNG，并标出色卡预计难以还原的颜色。黑色像素代表满墨，白色代表纸白。示例使用公开 **GRACoL 胶印特性表**；自有孔版机须用自己的测量表。算法、字段和实验问题见 [试验设计](DESIGN.md)。

![原创海图的目标、软样、色差图、两张灰版及超阈值掩码](examples/demo/contact.jpg)

## 运行原稿

Python 3.10+，依赖为 NumPy、SciPy、Pillow。以下命令从本目录运行。输出路径须为新目录，便于追踪不同墨量及纸色。

```bash
python -m pip install -r requirements.txt
python ink.py separate --condition examples/tr006/condition.json \
  --chart examples/tr006/patches.csv --art examples/demo/soundings.png \
  --limit 160 --levels 33 --threshold 4 --tolerance 0.25 --out run-soundings
python scripts/verify_export.py run-soundings
```

[原创目标图](examples/demo/soundings.png) 的绿色浮标和暖色底纸可用来查域外掩码。完成样例中，底纸和浮标在阈值 4 下均超界；水盆内的主要等深面大多可达。图样输出 580 × 690，约 300 DPI，998 种可行覆盖率中实用了 59 种。双版最浓处合计 159.22%。[左版](examples/demo/separation/plate-1.png) · [右版](examples/demo/separation/plate-2.png) · [校样](examples/demo/separation/proof.png) · [色差热图](examples/demo/separation/heat.png) · [域外掩码](examples/demo/separation/outside.png) · [完整报告](examples/demo/separation/report.json)

| 文件 | 读法 |
|---|---|
| plate-1.png、plate-2.png | 依条件文件 inks 顺序给墨筒配版。EXIF 已转正，两张图尺寸、方向、物理分辨率相同。 |
| proof.png | 两张最终版的覆盖率经色表预测，再转为带描述的 sRGB 供显示。显示域外的预测 Lab 会映射到最近的通道边界。 |
| deltaE00.tif、heat.png | 单通道浮点 TIFF 给出每个目标像素与选中配方的 ΔE00。暖白＝0，橙色＝阈值，暗红＝两倍阈值及以上。 |
| outside.png | **白**表示枚举范围内最小可达 ΔE00 仍超过阈值；黑表示至少一种配方达到阈值。此掩码使用最优色差，热图使用实际选中的配方。 |
| report.json | 纸墨条件、文件 SHA-256、DPI、候选数、实际墨量、色差分位数、域外像素数、留出及复印差异。 |

图稿须为不透明 RGB 单帧，内嵌 ICC 时由 LittleCMS 转成 sRGB。PNG 的 sRGB 标志同样有效。已知无描述图稿确为 sRGB 时加 `--assume-srgb`。无分辨率时以 `--dpi 300` 等数值声明用途。适用于已栅格化的中小幅排版图；枚举时间随图中独特 RGB 数及可行配方数增长，图像数组保存在内存中。

## 打印自己的校准格

1. 参照 [条件示例](examples/tr006/condition.json) 创建 studio.json。新建条件 id，设 source_kind 为 studio_measurement，填写实际机型、纸批、两墨筒名称、实际墨序、测量仪器/模式/衬背。调整纸、墨序或印刷设置后另建 id。样本 CSV 每行均校对 id。
2. 运行下列命令，以同一倍率和原方向印两张灰版。默认格内为 9×9 色块；每格中心约距相邻中心 12.7 mm（300 DPI）。四角十字作套准，左上角有方条。只在表列中心测色，纸白在左上，向右增加第一墨，向下增加第二墨。图案与表格见 [样例](examples/demo/chart)。
3. 将 D50、2° Lab 写入 measure.csv。fit 色块组成完整规则网格，holdout 色块完全留出。校准格按最终 8 位灰值换算实际百分数。每个位置在独立复印中再测得的数值，可用相同覆盖率加一条 repeat 行，并分配唯一 patch 标识。报告会把此行与原同位色块配对；复印信息由记录者保证。
4. 用自己的图稿运行 separate。超限区域可在允许的墨量区间内重新分版，重要区域仍须实印比色。

```bash
python ink.py chart --condition studio.json --levels 5 --out chart-run
python ink.py separate --condition chart-run/condition.json --chart chart-run/measure.csv \
  --art artwork.png --limit 140 --out edition-01
```

CSV 必填字段为 condition、patch、role、first_pct、second_pct、L、a、b，覆盖率范围 0–100。fit 色块的两个轴都须覆盖 0、100，且每个组合唯一齐全；额外列如测点像素位置可保留。工作室应保管条件、原始读数与两张校准版。L 值取 0–100，本实现接收 a、b 范围 −200 至 200。光源和观察者仅接收 D50 与 2deg。不同印序、荧光、扫描仪配置、套准偏移、干燥时间与墨层波动都可能改变实物观感。

## 配方选择

网格内以 Lab 双线性插值预测。色版输出 8 位，先把每墨等距候选转成实际字节，再按总墨上限筛选。对每一独特色求全部候选的 CIEDE2000。最优值加容差范围内先挑总墨量小的配方，墨量相同则取色差最小者。默认进行一次同步四邻域修正，在相近目标色（ΔE76 ≤ 8）及原色差容差内，选择更接近邻域平均覆盖率的已有配方。加 `--no-smooth` 可检查差异，`--tolerance 0` 可要求最优色差。域外判定只涵盖当前 levels 和墨量上限，不推断连续印刷色域边界。

## 检验证据

| 条件与参照 | ΔE00 中位数 | P95 |
|---|---:|---:|
| 25 个拟合点，86 个已知留出配方，预测对公开 Lab | 0.184 | 0.947 |
| 同一批留出，四个角点拟合 | 1.234 | 2.555 |
| 将同一批留出 Lab 转为 sRGB 目标，反算后由公开 9×9 表评分 | 0.853 | 6.181 |
| 同 sRGB、同枚举格与同 160% 墨量，反红/反绿通道基线 | 5.729 | 15.949 |

后两行的评分是已发表特性表的局部插值，按原 Lab 目标比较，含 sRGB 剪裁与输出墨量限制的影响。86 个留出色中 3 个原始配方超过 160%。这里没有物理复印样，复印差异留空。公开表未提供本工作室孔版机的绝对色准或重复性；合成测试单列。见 [留出逐色记录](docs/evidence/heldout.csv)、[实际命令及结果](docs/evidence/README.md)、[公开数据来源与许可](examples/tr006/SOURCE.md)。

```bash
python scripts/v0.py
python scripts/score_holdout.py
python -m unittest discover -s tests -v
python scripts/verify_export.py
```

## 印作上的复测条

```sh
python proofstrip.py make examples/demo/separation examples/tr006/condition.json examples/tr006/patches.csv /tmp/ink-strip
python proofstrip.py verify docs/evidence/v3-simulated-reading.csv
```

V3 从已导出的两张灰阶版读回真正使用的墨量，选出总墨量最高的配方，再按画面像素数补到最多 12 色。两层复测条以 300 dpi 输出，按从左到右的 P01、P02 顺序测量，填入表末三个实测 Lab 列，再运行 verify 读出各色块的 ΔE00。表中保留每个配方在原稿的像素数、两版灰度对应的墨量编码和预测 Lab；出片文件的散列记录在 source.json。随附复测样例将预测亮度人为下调 0.5，只验证读数流程。[可印复测条与空测量表](examples/demo/check-strip/) · [合成复测结果](docs/evidence/v3-simulated-delta.csv)

V2 已拒绝重复 CSV 列名。独立初审使用含两列 L 的色表将白图误算为近黑，修订后在读取源数据时返回明确错误。[重复列反例](docs/evidence/v2-source-error.txt)

[独立评审与修复复验](reviews/README.md)

[本批数据、作品材料和依赖的来源与使用条件](../_lab/batches/20261202-05fda3b412/sources.md)
