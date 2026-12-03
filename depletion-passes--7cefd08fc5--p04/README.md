# Depletion passes · 移除调查笔记本

给生态学野外课的交互实验。将同一封闭样区的逐轮移除数输入 **Catch by pass**，设定搜索上限，按 **Fit survey**，得到调查前的整数丰度、共同捕获概率、逐点剖面及支持范围。试着把 `12,5,3` 的顺序颠倒。总捕获同为 20，但对初始数量的推断会改变。

**V3 新增远尾检验。** 在相同上限 100 下，`12,5,3` 的所有充分大丰度均被似然支持排除，而反序 `3,5,12` 仍支持任意大的丰度。FSA 案例将上限由 164 提高到 800，远尾从未定变为排除。[解析推导](stages/tail-derivation.md) · [逐点高精度验证](evidence/v3/tail-convergence.csv) · [桌面演示](evidence/v3/desktop.png) · [手机演示](evidence/v3/mobile.png)

## 运行与复现

在本目录运行以下命令，用浏览器打开 http://127.0.0.1:8044/ 。页面在本地计算，无 API、账号或外部字体。

```sh
python3 -m http.server 8044 --bind 127.0.0.1
```

以下命令相互独立。CLI 与网页共用 model.js。验证脚本需要 Python 3.9+ 和 Node.js 18+；网页只需现代浏览器。浏览器复验另需 Python Playwright 和 Chromium（在 PATH 中）。使用临时目录可避免覆盖留档。

```sh
node cli.js '[12,5,3]' 100
python3 stages/v0.py 3 1 0 --cap 10
PYTHONDONTWRITEBYTECODE=1 python3 experiments/reproduce.py /tmp/depletion-rerun
PYTHONDONTWRITEBYTECODE=1 python3 experiments/tail.py /tmp/depletion-tail
python3 experiments/browser.py /tmp/depletion-screens
```

输入为按时间排列的 2–60 个非负整数，上限为从捕获总数到 50000 的整数。点估计为搜索域最优丰度。relative likelihood（纵轴）取该点似然与扫描最大似然的比值；虚线处约为 0.147，对应两倍对数似然差 3.84146 的描述性阈值。橙色文字区分点估计触顶、仅支持范围触顶两种情形。上限被保留时，报告搜索内支持，不推断有限上端。全零捕获时所有 N 都可最大化似然；N=0 时任意捕获概率均可，正 N 时 p=0。

## 结果与限制

|调查|最大值（给定搜索内）|支持的 N|
|---|---:|---|
|12,5,3；上限 100|21，p=0.5882|20–35|
|3,5,12；上限 100|100，p=0.0692；触顶|34–100，触顶；V3 支持远尾|
|77,50,37；上限 800|238，p=0.3216|195–370|
|0,0,0；上限 25|无法识别|0–25 均可；触顶|

每一轮条件于剩余数量进行二项抽样，且捕获个体从后续调查中移除。候选 N 的总暴露 E 为每轮开始时个体数之和，p=C/E。组合数连乘折叠为 N! / ((N−C)! ∏cᵢ!)；对数系数随 N 递增时只更新 log1p(C/(N−C))。逐轮独立检测、同质且恒定的检测率、相等努力及调查期间封闭属于模型前提。数据无法独自检验全部前提，支持集合也没有保证的 95% 小样本覆盖率。

[预先登记的反驳标准与参照](stages/research.md) · [界面方案](stages/design.md) · [阶段实测](stages/history.md) · [原始输入](experiments/cases.json) · [逐点结果](evidence/v1/profile.csv) · [汇总](evidence/v1/summary.json) · [桌面](evidence/v1/desktop.png) · [窄屏](evidence/v1/mobile.png)

## V2、V3 实验

评审复现了观测序列被误标为拟合序列，以及低捕获率被四舍五入为零。V2 改正标签，直接标示虚线阈值。[0,0,2 的窄屏复验](evidence/v3/small-detection.png) 显示上限 50000 时每轮捕获概率为 0.00133%。不同序列只要在相同轮数下具有相同的捕获总数和轮次加权和，其相对剖面完全相同。内部峰值不能单独诊断捕获率恒定。

V3 在原扫描之外增加对数似然极限和全域峰上下界，CLI 的 `tail` 字段给出极限、未扫描范围的似然上界、极限偏差范围和状态。构造的界可能较松，跨过阈值会标为未定；当前方法不定位远尾起始的具体整数。60 位 Decimal 复算 N=10¹² 的最大对数差 2.27×10⁻⁹。192 组搜索设置下的 94,048 个额外候选均位于搜索外上界以内。[预定拒绝条件](stages/tail-protocol.md) · [尾部上界探测结果](evidence/v3/tail-envelopes.csv) · [验证摘要](evidence/v3/tail.txt)

## 方法参照与材料来源

2026-12-02 核对以下来源。第一项使用论文出版记录及 FSA 对方法的说明，未取得付费全文。

- Moran (1951) 是同一捕获概率的经典似然模型来源。项目用有界整数枚举将每个丰度候选显式呈现。[论文出版记录](https://doi.org/10.1093/biomet/38.3-4.307)
- White、Anderson、Burnham、Otis (1982) 的闭合总体教程以学生为对象，说明估计初始丰度的适用范围。此处只实现封闭样区的移除调查。[USGS 教程简介](https://www.usgs.gov/publications/capture-recapture-and-removal-methods-sampling-closed-populations)
- Ogle 与 Wheeler 的 FSA 文档提供同一模型的连续拟合值、搜索倍数风险及其他不同估计器。以其示例的三个事实性计数及 Moran 输出作外部数值对照。离散支持范围可与连续端点作量级核查。[FSA removal](https://fishr-core-team.github.io/FSA/reference/removal.html)

- 另核对 2021 年综述《Removal modelling in ecology》公式 1–3 的条件二项乘积与等价多项式，并将公式 2 作为独立小样本原型的依据。[公开全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC7932160/)

其余计数为本项目自造合成案例，未使用观察记录、第三方图像或字体文件。代码、图形、截图和实验输出由本项目生成，适用仓库许可。

[独立评审和终验记录](REVIEW.md)
