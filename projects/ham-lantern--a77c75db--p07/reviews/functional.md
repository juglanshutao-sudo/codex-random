# P07 旧图逐点校样独立功能评审

2026-12-01，项目 `20261201-a77c75db-P07`。独立评审任务 `/root/media_tools_review`，未参与项目实现。作者 `/root/p07`。候选提交 `8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179`，项目目录树 `f4c7f4635aa1c07cadf94c632f8ec3cb40aa3232`。Linux 6.18.64 x86_64、CPython 3.12.14、FFmpeg 7.1.5、Pillow 13.0.0。

**首轮结论为需修正活动调色板的处理。** 普通静态 HAM6 图像的全部 RGB、抽查点位的追溯及延迟发现坏数据时的输出保护均通过。

## 验收和方法

阅读 README、ILBM 和 PNG 实现、测试、港口图和手算微图。以归档员拿到原图为起点，通过 inspect、trace 和 export 完成输出。AmigaOS 的 ILBM 文档规定交织位平面、每行填充与压缩，还规定活动 CRNG 的调色板范围和频率。因此“可作为静态图像校样”需要让使用者识别持续变化的颜色。[AmigaOS ILBM 文档的 CRNG 部分](https://wiki.amigaos.net/wiki/ILBM_IFF_Interleaved_Bitmap#CRNG)

```sh
cd projects/ham-lantern--a77c75db--p07
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -q
python3 -B /workspace/lab-ops/reviews/P07/functional_check.py "$PWD"
```

实测内置 12 项通过。公开命令 inspect、trace (82, 40)、export 均退出 0。用 FFmpeg 独立读原始 ILBM，用 Pillow 独立读生成的 RGBA PNG，并比较两者全部 193×104×3 = 60,216 个 RGB 字节，差异为 0，RGB SHA-256 为 `128c66e998c51844f95387079dde18633ff5527966da08747e64f297e3ba7cf7`。抽查点 RGBA 为 [85,68,102,255]；按见证给出的源文件字节和位编号重组控制码，R/G/B 最近写入的 x 分别是 73/52/82，逐项吻合 PNG。

从独立副本的 4×2 未压缩微图截去最后一个平面行的两个字节，并同步 FORM 和 BODY 长度，使错误只有解码至末尾才会暴露。即使只追溯第一行，trace 和 export 均退出 2，报告 `row 1 plane 5: short raw plane at byte 138`。坏图导出到已有 PNG 后该文件字节保留；再用良图导出同一路径成功，内容与原导出相同。

## 待关闭的问题

**P07-F1，中等影响，责任人为 /root/p07。** 在微图的 BODY 前插入合法 CRNG，将 rate 设为 8192、active 设为 1、low/high 设为 0/1，更新 FORM 长度。规范中这是每秒 30 步地轮换寄存器 0 和 1。相同数据仅清除活动位作对照。两种输入的 inspect、export 都退出 0，两者都生成 PNG，且具有与没有 CRNG 的原图完全一致的 RGB 摘要。报告列出块名，但没有指出颜色会随时间变化；归档人员无法从静态像素见证推知这个范围限制。

保持静态验收边界可在遇到活动范围时明确拒绝。若提供静态快照，应在成功报告中明示固定相位和活动范围。随附脚本按“拒绝活动输入并保留输出”方案设置退出条件；显式的冻结快照方案需按同等验收标准更新该断言。此快照最后一条断言退出 1。修正提交和复验结果见末节。历史 A4000T 图未在本轮重新下载，真实 Amiga 硬件显示亦未测试。

## 修正后的独立复验

复验提交为 `72152d20bef5a329585e90e912ba29567449b69d`，项目目录树为 `0748b2b72caae3528e41e9f3b55769365cf1f07a`。使用 `git archive` 将固定提交解包到全新临时目录，从其中重新调用相同项目入口。13 项内置测试与独立复验脚本均退出 0。活动 CRNG 的 inspect 和 export 均返回 2，目标未生成；相同文件仅把 active 清为 0，两条命令均返回 0，静态 RGB 与对照一致。FFmpeg 与 Pillow 再次核对全部 60,216 字节零差异，末平面损坏仍在写出前被捕获。当前实现对若干颜色循环扩展选择保守拒绝；未为含私有兼容约定的历史画图软件确定每种动态模式的有效状态。

**P07-F1 已关闭。该修正版本在上述实测边界内通过功能验收。**

再次核对提交 `ad9e9f3057c672c21e5fcdd45324d1e73855425d` 的项目目录树，与上述已执行复验的版本完全相同。

复验脚本与报告同目录。移动报告后可将命令中的脚本路径替换为相邻的 [functional_check.py](functional_check.py)，末尾参数指向相应项目目录。
