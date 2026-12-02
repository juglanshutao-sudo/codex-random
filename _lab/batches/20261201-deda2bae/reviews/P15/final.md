# 逐格曝光单 · V3 独立终验

任务 20261201-deda2bae:/root/review_works，未参与项目实现。冻结提交 `1c1fabad6039cbff783c24d2c5d656dd261a5fb4`，项目树 `14e6615161f9e20d0157f69411f507dbc639c4b0`。

独立复验通过。Linux、CPython 3.12.14、Pillow 13.0.0、FFmpeg 7.1.5、Chromium 156.0.8078.79、Poppler。V1 CSV 错误定位缺陷已修复，新增可打印校样的跨画格、跨图层分页和实际成品均获得支持。

- 在搬迁后的项目副本重试 V1 原反例：第 7 格未闭合引号准确报告「sheet.csv 第 7 格（起始行 8）」。前面已有合法跨行备注时仍指第 7 格，起始物理行随之为 9；表头报第 1 行。改第 5 格灯光后 FFmpeg 再解码32格，变化仍限于第 5、6 格；原成片 RGBA 拼接 SHA-256 为 3342bc03362c985ab398fc94c66889077edc70fc43b447ac07a3748c42b485f6。119fps 清除保持反例继续通过。见 final-independent.txt、final-regression.txt。
- 用 Poppler 的 pdftoppm 打开发行版 evidence/tide-signal-proof.pdf，逐页实际看四张渲染图；页 1–4 分别列 1–8、9–16、17–24、25–32 格。末页第 32 格标注 00:02+07、接首格；换画缩略图、保持画号和透明底格可分别辨认。
- 独立制作 9 格 5 层镜头，第九格明确清空第五层，备注含中文及 PAGE TRANSFER。从 shoot.py render 的真实校样 HTML、帧图和缩略图，通过 Chromium 打印成新的四页 A4 横向 PDF，再经 Poppler 打开四页。第 1、2 页同是前 8 格，按层 1–4 和层 5 分开；实际查看末两页，第 9 格 00:00+08 与备注均完整，页 3 为原四层，页 4 的 marker 标有透明棋盘格与清空动作。独立输出最后一格 PNG 为 432×244。见 final-print.txt。验证到数字印刷成品，未使用实体打印机。

## 普通克隆复现

在含本批评审档案及冻结提交的仓库根目录执行。以下只把指定提交的单个项目解出到临时目录，评审脚本从当前交付版读取。所有脚本保留无参数时读取原快照的用法。本次实际另复制到 `/tmp/deda-works-v3/relocated/shot`，以该新路径作为参数重跑下列关键复核。

```sh
revision=1c1fabad6039cbff783c24d2c5d656dd261a5fb4
project=exposure-ledger--deda--p15
checks="_lab/batches/20261201-deda2bae/reviews/P15"
test "$(git rev-parse "$revision:$project")" = 14e6615161f9e20d0157f69411f507dbc639c4b0
work=$(mktemp -d)
git archive "$revision" "$project" | tar -x -C "$work"
python -B "$checks/final-independent.py" "$work/$project"
python -B "$checks/final-print.py" "$work/$project"
```

打印复验脚本需要 Python Playwright、系统 Chromium（/usr/bin/chromium）及 Poppler 的 pdftotext/pdftoppm；可将第二个参数设为新的输出目录以保留 PDF、逐页 PNG 和摄影表。
