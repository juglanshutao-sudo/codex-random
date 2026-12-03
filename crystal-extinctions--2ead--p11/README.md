# 晶胞消光分解台

选择 P、I 或 F 常规晶胞，修改一个基元内的点散射体，在倒易截面上点选反射，查看中心化与基元各自的相位和。默认算例采用金刚石型几何和两个相等的单位权重。

## 打开工作台

需要 Python 3.10+，运行仅使用标准库。在本目录执行以下命令，再打开终端显示的本机地址。默认端口 8111，使用 `--port 0` 可自动选取空闲端口。

```sh
python serve.py
```

默认反射为 (2 0 0)。在页面下方将 C2 的权重改为 `1/2`，点击“应用晶胞并计算”。中心化因子保持 4，基元因子从 0 变成 1/2，总强度从 0 变成 4。在图上选 (1 0 0)，即使更改了权重，面心平移仍然使反射消失。键盘可 Tab 进入图、用方向键移到邻点、按 Enter 查看。图上符号编码消光来源，大小无强度含义。导出按钮保存当前 l 层的 81 个点。

## 固定同一反射比较权重

点击证书下方“比较权重扰动”，选择 C2，填入 `1/2`，点击“比较同一反射”。原始晶胞与单点扰动的 C、B、F、I 和消光判定并排保留。继续选 (1 1 0) 可见原晶胞 C=B=0；扰动后 B=1/2，C 仍为零。两次强度均为零，消光原因从双重变为仅中心化。命令行可输出相同的成对 JSON 证书。比较期间导出的 CSV 对应原始晶胞。修改原晶胞或结束对照可开始另一项试验。

```sh
python crystal.py contrast 1 1 0 --site 2 --weight 1/2
```

## 批量计算和证书

```sh
python crystal.py probe 1 1 1 --cell examples/diamond.json
python crystal.py section --layer -1 --radius 4 --cell examples/diamond.json > layer.csv
python -m unittest discover -s tests -v
```

`probe` 的 JSON 证书列出每个常规晶胞平移与每个基元散射体的归一化分数坐标、权重、四分之一周的相位余数和复贡献。复数按字符串数组 `[实部, 虚部]` 输出。CSV 的 C、B、F 各有实部和虚部，I 为精确有理数。cause 取 present、centering、motif、both；origin 单独指出 (0 0 0) 前向散射项。坐标为常规晶胞的分数坐标，每个基元由中心化平移复制一次。对同一坐标重复输入会叠加其权重。每个晶胞接受 1 至 24 项，允许零或负的实有理权重，指数限 ±10000，CLI 截面半宽为 1 至 12。分子和正分母各最多 8 位，用整数或分数文本表示；坐标与晶胞相差整数即等价。

## 结构因子与消光

取 H=(h,k,l)，T 为中心化平移集合，r 为基元位置。相位符号约定为正。每一项落在四次单位根上。

```text
C = Σₜ exp(2πi H·t)
B = Σⱼ wⱼ exp(2πi H·rⱼ)
F = Σₜ,ⱼ wⱼ exp(2πi H·(t+rⱼ)) = C × B
I = Re(F)² + Im(F)²
```

默认算例逐步结果如下。

|h k l|C|B|F|I|判断|
|---|---:|---:|---:|---:|---|
|2 0 0|4|0|0|0|基元相消|
|2 2 0|4|2|8|64|允许|
|1 1 1|4|1−i|4−4i|32|允许|
|1 0 0|0|1+i|0|0|中心化消光|
|1 1 0|0|0|0|0|两个因子分别为零|

“基元相消”相对输入的平移和散射体分解命名。在真实空间群中，滑移面等对称性还可能约束相应的基元排列。修改单个权重的试验可以改变完整的空间群对称性。

## 教学依据与范围

- IUCr 的教材从坐标给出每项相位，并说明 X 光原子散射因子随角度变化。这里将权重固定为有理数，使学生能追溯每一项并精确判零。实验数据还涉及角度、温度与仪器条件。[结构因子计算](https://www.iucr.org/what-we-do/education/pamphlets/introduction-calculation-of-structure-factors)
- IUCr 词典表一分别给出 I 的指数和偶数条件及 F 的同奇偶条件，后续区分滑移面和螺旋轴的条件。模型用这两条格心规则核对三维有符号枚举，保留给定基元的独立判定。[衍射条件](https://dictionary.iucr.org/Reflection_conditions)
- Gemmi 的 GroupOps.is_systematically_absent 用完整群操作检查系统消光。当前实现覆盖三种中心化平移，逐项给出具体有理基元的贡献。实际使用 Gemmi 0.7.3 独立核对 Pm−3m、Im−3m、Fm−3m，共 2187 项，零差异。[Gemmi Symmetry](https://gemmi.readthedocs.io/en/latest/symmetry.html)
- 实验室历史的“粉晶对峰台”输入实验峰列，按角度合并反射族并容差匹配候选相。本工具保留单个有符号 hkl，可以解释互相抵消的因子、双零及权重扰动。两者都用结构因子，目标、输入和最终证据各异。历史标识 `20261202-c42c47-P05 / powder-witness--c42c47--p05`。

## 验证与设计

7 组自动化测试覆盖 1029 个有符号 hkl/晶格组合的独立常规晶胞展开、Friedel 共轭、平移强度不变、置换、CSV 和无效输入。Python Playwright 与 Chromium 仅用于浏览器复验，安装后用 `python tests/browser.py` 获取桌面与手机实拍以及交互结果。两端测试实际下载并解析导出的 CSV。

如需复验外部比较，在独立 Python 环境安装 `gemmi==0.7.3`，然后运行 `python tests/reference_gemmi.py`。每个晶格枚举 729 个指数，原始报告见 [Gemmi 对照](evidence/v3-gemmi.json)。

查看 [V0](stages/V0.md)、[V1](stages/V1.md)、[V2](stages/V2.md)、[V3](stages/V3.md)、[四种设计方向](stages/DESIGN.md)、[桌面实拍](evidence/v3-desktop.png)、[手机实拍](evidence/v3-mobile-selection.png) 和 [浏览器原始结果](evidence/v3-browser.json)。2026-12-03 读取 Codex Designer 的 Wish 原生设计方法与工具说明，用四种界面方向比较收敛设计，独立评审另行记录。界面和几何符号由项目代码绘制，无第三方图像或打包字体。

[手机权重对照实拍](evidence/v3-mobile-contrast.png) · [桌面对照实拍](evidence/v3-desktop-contrast.png) · [110 扰动证书](evidence/v3-110.json)。历史源文件归档在 evidence/baselines/，可解包到独立目录并按当期清单校验。

## 发布与独立复验

[独立审查与修正记录](reviews/independent.md) · [可直接查看的成果](evidence/v3-desktop-contrast.png) · [三项参照及选题依据](../_lab/batches/20261202-2ead8e54c8/briefs/P11.json)

本项目的最终源码、数据和实测记录与提交 `c132e2481504` 对应。各阶段清单保留当时版本的指纹，发布后的归档文件可用[整包校验](../_lab/batches/20261202-2ead8e54c8/verification/)核对。
