# 磁带库的夜班 · 交付与复验

两台驱动器共用一只机械臂。改派一次即可逐读者比较两条班次，并带着分歧在终端和网页间接班。

重开示例双线档后输入 compare，查看第 14 个决定如何改变交班及每位读者的等待。

[演示或可用原件](../docs/comparison-390.webp) · [验证材料](../examples/experiment.json) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。

```sh
node cli.js --replay examples/experiment.json
```

也可在浏览器打开同目录的 `index.html`。

复验命令为 `node test.js`。依赖及可选工具见项目 README。

## 范围与评审

这是固定设备和作业规则的调度游戏。已测本地终端及 Chromium，未经实体磁带设备验证。

[游戏终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-games.md)。初轮记录见 [V1 评审](../../_lab/batches/20261202-aab35e60dc/reviews/games-v1.md)。

## 立项依据

[CERN CTA mount scheduling](https://videos.cern.ch/record/3000324) · [TALICS³](https://arxiv.org/abs/2405.00003) · [An Exact Algorithm for the Linear Tape Scheduling Problem](https://fred-suter.com/files/publications/tape-icaps22.pdf)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
