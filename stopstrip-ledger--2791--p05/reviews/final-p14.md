# P05 最终独立复验

评审人为 /root/p14，未参与 P05 设计、实现或此前评审。冻结提交 e685c1ec8bf90f416fcd1321e4896e270f39ea1a，项目树 3cde54d1fbc7a274710aefa683cede3a3874f318，2026-12-01。复制至独立临时目录后运行，Linux 6.18.64 x86_64，Python 3.12.14，Inkscape 1.4，Poppler 25.03.0。

## V1 的日志错配

运行 `bash verify.sh`，10 项单测与 CLI 示例通过。另用四区已标识日志运行 `python3 stopstrip.py audit examples/thirds.json examples/ilford.csv --csv`，以及一个以 3 秒为基础的新四区计划，两次错配均退出 2，标准输出空，错误流实际为 `stopstrip: plan ID mismatch; check the code on the printed card`。这也覆盖同区数、不同曝光设置的错配。正确计划上，带标识的错盖记录和去掉标识的旧日志都重建 2、10、14、16 秒；只有旧日志输出 `legacy journal; plan identity unconfirmed`。使用 `journal` 生成的模板为 F5D67A-742C00，与标准四区记录相同。读 stopstrip.py 核实关联以计划设置为单位，同设置不同试验仍需各自存日志。

## V1 的十二分区纸面间距

独立新建 `plan --base 1501 --step 1/12 --tick 0.01 --bands 12` 后用 `card` 制卡；分别使用 `inkscape edge.svg --export-filename=edge.pdf`，`pdftocairo -png -singlefile -scale-to 1150 edge.pdf edge-view`，对标准七区样例亦重新渲染并以 950 像素长边打开。实际阅览两张光栅：12 区卡 A–L 每个秒数各在独立格，B 的 1590.25 与 C 的 1684.82 可逐格辨认，单位在共用标题。每一行左侧遮盖区递增，Actual s 与 Covered # 都有落笔线，卡底印有编号 746E34-1129A6；7 区卡对应 0C49D1-722A58。两张均无可见裁切。图像 SHA256 分别为 dd284e779278ae7bdecca32a09969148aa55cddeb09e9776636b963b42068325 和 7053228d788a5820dcf28a76433ae68051efe29c81bb63d9d6727c134bc3f188。

`python3 experiments/printcheck.py` 重新生成真实 PDF 并使用 Poppler 字形框及光栅像素得出下列原始输出。V1 密集相邻标签相距 0.227 pt；V3 每格字符距单元边界最少 1.34 mm，此项按不同的边距定义分别记录。

```text
7 timing labels: minimum cell-edge clearance 9.83 mm
7 bands: Pages:           1, Page size:       595.276 x 841.89 pts (A4), 49 mask cells match.
12 timing labels: minimum cell-edge clearance 1.34 mm
12 bands: Pages:           1, Page size:       595.276 x 841.89 pts (A4), 144 mask cells match.
```

判定：两项问题均通过复验，普通核心流程通过。结论覆盖数字印前和曝光时间账，不包含实体打印、灯源与相纸试验。
