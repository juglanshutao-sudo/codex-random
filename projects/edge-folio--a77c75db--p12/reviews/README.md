# 书口暗画工房 · 研发与审查记录

负责人为 /root/p12。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `962a763026639982d227e69287a3229a4978a353` 建立干净副本，执行了 6 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P12.json)

双图拆成 36 叶纸带，可试错装、下载纸样并反向重组。双面 714,240 像素逐点相同，四页 A4 PDF 抽验 128 个色点，最大单通道差 5/255。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/visual|[8cfaed5f](https://github.com/juglanshutao-sudo/codex-random/commit/8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[先看截图的独立视觉观察](visual.md)|/root/visual|[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　七叶非对称数字图校验正反叶序与带内方向，双面逐像素恢复。
- **V1**　工作台提供替换画稿、正反扇预览、嵌图工程、A4 印件和跨设备重开。36 叶双面严格重组通过。
- **V2**　修正错装 4↔5 时选中无关书位的显示；修正首叶横移 8 mm、改打印样式及裁标仍通过读回，正常版保持零差异。
- **V3**　增加实际 PDF 的毫米坐标抽样、七档双面裁偏实验及整图留白模式。出血 0.75 mm 条件下向内裁偏 0.5 mm 的数字模型露白 40%。

## 复验与适用范围

PDF 与数字印样已核对。实体打印、裁纸与装订尚未制作，纸张厚度、渗色及装订刚度有待实物测量。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python3 -m http.server 8080 --bind 127.0.0.1  # 在浏览器打开 http://127.0.0.1:8080/
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
