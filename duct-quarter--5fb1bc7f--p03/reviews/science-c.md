# 独立科学评审 C · 管道匹配

## V1　扫描复现，阈值相等时的互易性失败

冻结提交 `fc0786aa9944ebef3d2da02016482fa5a8779570`，归档项目子树解入个人临时目录。先打开冻结的桌面与移动图，仅凭图及“选择管道并判读匹配频带”的目标书面记录观察，再看项目文档及源码。默认 1→4 cm² 的绿带 802.1–1197.9 Hz，16 倍面积且两误差 +10% 时设计点超限，图例、反射率、频带语义均可辨。实际用 Chromium 156.0.8078.79、项目自身 HTTP 服务及控件改参、计算、保存、刷新、重开、导出。Python 3.12.14。命令：

```sh
python duct.py study /tmp/duct-review-study
python verify.py
python verify_ui.py
python reviews/science-c-evidence/probe.py /tmp
```

60 工况、180 方法行与冻结表及判决 JSON 逐字节相同，5 项自检通过。全网格最大功率守恒残差 7.77×10⁻¹⁶。独立操作包括相反方向、相同面积和刚好等于阈值；每次均下载并读取 361 行谱。4→1 与 1→4 在 5% 阈值时结果一致；1→1 的三种方案均报告全窗达标。

**需修正的边缘频带。** 填入口 3、出口 1、阈值 25%，其余默认。直连接头解析 R=((3−1)/(3+1))²=0.25，恒定贯穿扫频窗。表格却显示“25% | 0 Hz”，CSV 导出 0.2500000000000001，刷新重开同一配置仍错误。交换两个面积，显示“25% | ≥ 1,800 Hz”。用原方向将阈值仅改到 25.00000001% 也会翻转为全窗。这会把精确达标的方案判为失配。建议用两方向 25%、25%±10⁻⁸ 个百分点及不同共同密度回归；等值应全窗，明显低于阈值的情况保持原有判据。

另在桌面端，3→1 收缩与 1→1 等面积均保留向右扩张的三级管道图，图的可访问描述也固定写“三级扩张”，会误导选择管道形状。可依输入反映扩张 / 缩小 / 等截面，或以形状中性的示意识别各段。验证时对三个方向重开输入并核对图示。签署范围为理想模型数值与真实界面，不含声学台架验证。

[盲看记录](science-c-evidence/v1-blind.txt) · [反例实图](science-c-evidence/threshold-reversal.png) · [独立浏览器数据](science-c-evidence/v1-probe.txt) · [运行](science-c-evidence/v1-run.txt) · [哈希](science-c-evidence/v1-hashes.txt)

## V3　最终冻结版本独立复验

**判定：通过。** 完整冻结提交 `19479f602d45c85667343874fd589178c9951ff3`。从该树独立重跑 60 工况、180 方法行，两份登记产物与 V1 逐字节相同。一次 3,601 点独立密扫覆盖 189 条曲线，最低反射的最大绝对差 1.36×10⁻⁷。设计点失配后，另有窗内可用频带的登记工况数为几何级 8、算术级 4、直连 0。

用真实 Chromium 156 独立填入 1→3、3→1、1→1、4→1，下载每个输入的 361 行频谱，并保存和重开 3→1。25% 阈值下正反两方向直连均显示 ≥1,800 Hz；反向 CSV 的原始浮点 0.2500000000000001 得到正确的等号判决。观察实际截图及对应可访问描述，反向管道左宽右窄，等截面和扩张图也与输入相符。另在 1→16、段长 +10%、中段面积误差 0 的移动实屏上，设计点反射 7.922% 超限，同时独立读得最低点 909.09 Hz 和匹配带 838.1–980.08 Hz。V1 两个问题均关闭。

在独立归档副本的项目根目录执行（Python 3.12.14）：

```sh
python duct.py study /tmp/duct-v3-retest && python verify.py && python verify_boundaries.py && python verify_detuning.py && python verify_ui.py
python reviews/science-c-evidence/probe.py /tmp
```

[项目复验](science-c-evidence/v3-run.txt) · [独立输出](science-c-evidence/v3-independent.txt) · [原始数值哈希](science-c-evidence/v3-hashes.txt) · [反向管道实屏](science-c-evidence/v3-threshold-reversal.png) · [移动端失谐实屏](science-c-evidence/v3-mobile-retest.png)
