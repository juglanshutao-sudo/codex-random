# 20261202-2c70a828 · 新创作批次

本页为本批工作入口。研发目标、难点、输入输出和验收条件见 [16 项立项与 6 项备选](proposals.json)。第一轮候选中的水拓和诡盘因分别与 Float Ink、Spindle Atlas 重复而剔除。比较同期新接纳的水文流速断面法与听觉分组作品后，在 P07 和 P12 登记中明确了输入和机制差异。

共同登记提交 [c76c4c0](https://github.com/juglanshutao-sudo/codex-random/commit/c76c4c00ebb8fe01355681c9989a4397a1bb8425)，序号 1208–1223。登记事务基线 b5b2071；此前三次本地登记推送遇到非快进拒绝，均从远端最新状态重新查重与编序。最后一次推送后逐条回读远端 16 份 JSON，核对归属及内容。首个交付分支基线 1ae619a。[开工环境](environment.md)

## 交付与体验

16 项均通过对应范围的独立终验，其中 4 项探索各有三人复核，4 项实用软件以公开专业流程和数据为需求依据。24 组最终评审关系均绑定实际源码提交。P09 曾在 V3 终验退回，V4 关闭触控后按物理空格时多录一拍的问题。

[浏览作品与结果](gallery.md) · [离线交互展示](index.html) · [逐项证据与终验版本](release.json) · [阶段快照](stages.json) · [团队归属](team.md) · [资料与参照](reference-map.md)

从仓库或解压后的批次根目录运行 `python -m http.server 8000 --bind 127.0.0.1`，打开 `http://127.0.0.1:8000/_lab/batches/20261202-2c70a828/index.html`。要改谱、分析数据或重跑研究，进入相应目录并按项目 README 操作。

| 槽位 | 项目 | 阶段 | 最终独立复验 |
|---|---|---|---|
| P01 | [拉普拉斯反演的有效位](../../../laplace-balance--2c70a828--p01/) | V3 | [3 份结论](../../../laplace-balance--2c70a828--p01/reviews/README.md) |
| P02 | [双轴误差下的斜率](../../../axis-noise--2c70a828--p02/) | V3 | [3 份结论](../../../axis-noise--2c70a828--p02/reviews/README.md) |
| P03 | [少一个下影就靠近极值吗](../../../shadow-stair--2c70a828--p03/) | V3 | [3 份结论](../../../shadow-stair--2c70a828--p03/reviews/README.md) |
| P04 | [同幅度滤波器的能量先后](../../../phase-frontload--2c70a828--p04/) | V3 | [3 份结论](../../../phase-frontload--2c70a828--p04/reviews/README.md) |
| P05 | [退磁分量窗](../../../demag-window--2c70a828--p05/) | V3 | [1 份结论](../../../demag-window--2c70a828--p05/reviews/README.md) |
| P06 | [陶缘器量账](../../../rim-equivalents--2c70a828--p06/) | V3 | [1 份结论](../../../rim-equivalents--2c70a828--p06/reviews/README.md) |
| P07 | [盐峰流量簿](../../../salt-pulse-discharge--2c70a828--p07/) | V3 | [1 份结论](../../../salt-pulse-discharge--2c70a828--p07/reviews/README.md) |
| P08 | [流星有效天时](../../../meteor-exposure--2c70a828--p08/) | V3 | [1 份结论](../../../meteor-exposure--2c70a828--p08/reviews/README.md) |
| P09 | [双班放映室](../../../relay-matinee--2c70a828--p09/) | V4 | [1 份结论](../../../relay-matinee--2c70a828--p09/reviews/README.md) |
| P10 | [划光湖](../../../scratch-horizon--2c70a828--p10/) | V3 | [1 份结论](../../../scratch-horizon--2c70a828--p10/reviews/README.md) |
| P11 | [倒读字铺 · Turntype](../../../turntype--2c70a828--p11/) | V3 | [1 份结论](../../../turntype--2c70a828--p11/reviews/README.md) |
| P12 | [分耳织谱 · Ear Loom](../../../ear-loom--2c70a828--p12/) | V3 | [1 份结论](../../../ear-loom--2c70a828--p12/reviews/README.md) |
| P13 | [终端字节织机](../../../terminal-loom--2c70a828--p13/) | V3 | [1 份结论](../../../terminal-loom--2c70a828--p13/reviews/README.md) |
| P14 | [拼缝取样台 · Swatch Seam](../../../swatch-seam--2c70a828--p14/) | V3 | [1 份结论](../../../swatch-seam--2c70a828--p14/reviews/README.md) |
| P15 | [三道门的余响](../../../three-door-chimes--2c70a828--p15/) | V3 | [1 份结论](../../../three-door-chimes--2c70a828--p15/reviews/README.md) |
| P16 | [无名三元组](../../../nameless-triples--2c70a828--p16/) | V3 | [1 份结论](../../../nameless-triples--2c70a828--p16/reviews/README.md) |

## 能力边界

四项研究分别标出了采样范围、分布假设、证明条件与滤波器长度。P07 复算了现场观测，未取得独立现场流量真值。P10 已验证数字光位和可打印标定片，未做实体试刻。P11 完成盲读记录与回改流程，未测人群辨识率。P12 和 P15 实际播放、导出并测量了数字音频，未测实体耳机或人耳主观感受。

[P09 的 V3 退回报告](../../../relay-matinee--2c70a828--p09/reviews/visual-final.md) · [P09 的 V4 复验](../../../relay-matinee--2c70a828--p09/reviews/visual-v4.md) · [P15 的声学与播放验证](../../../three-door-chimes--2c70a828--p15/reviews/art-final.md)

源码和各阶段审查基线由上表与交付记录追溯。远端工作分支为 `lab/20261202-2c70a828`，共享登记位于 `lab/coordination` 下本批次的 16 份记录。

16 项均从 Git 归档的干净解压副本再次运行了一条项目检查。[命令与实测输出](bundle-smoke.json) · [作品逐项参照](reference-map.md)。整包元数据和评审链接可运行 `python _lab/batches/20261202-2c70a828/verify.py --bundle` 复核。

[展示页桌面与手机实际操作复核](gallery-review.md)
