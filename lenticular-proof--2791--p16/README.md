# 柱镜校样台

把 2–16 张对齐的 PNG 源帧交错成带实尺寸信息的印刷栅格，用同一工程生成候选 LPI 校准条。独立的回读命令可以对交错文件逐像素验收，识别错序、相位错误或密度丢失。适合能控制打印缩放、有柱镜片可做实物校样的创作者。

![从交错 PNG 实际解出的《South Shoal》四个视图](demo/contact.png)

[查看往返播放](demo/tilt.gif) · [对照灯室细节](demo/lantern-detail.png) · [查看交错原图](demo/proof/interlaced.png) · [下载校准条](demo/proof/pitch-chart.png) · [查看样例工程](demo/shoal.json) · [读预检报告](demo/proof/preflight.json)

## 打开样例

在本目录使用 Python 3.11 或更高版本，验证环境为 Python 3.12.14 与 Pillow 13.0.0。创建虚拟环境后安装唯一依赖。已有该版本 Pillow 时可直接运行，不需要联网。

```sh
python -m pip install -r requirements.txt
python proof.py build demo/shoal.json my-proof
python proof.py check demo/shoal.json my-proof/interlaced.png second-read
```

成果位于指定的新目录。样片以 600 图像像素/英寸输出，1200 × 780 像素对应 **50.8 × 33.02 mm**。校准条自带独立尺寸和 25 mm 量尺。文件预览软件可能缩放显示，送印时请打开原 PNG。

## 制作自己的翻转图

1. 在同一个 RGB 色彩空间完成对齐、裁切，导出不透明、同尺寸 8 位 RGB PNG。源帧像素尺寸决定印刷尺寸，例如 600 PPI 的 4 × 6 英寸图稿应有 2400 × 3600 像素。工具使用原始 RGB 数值，不处理软打样、ICC 转换或 CMYK 分色。
2. 建立工程。命令中图片的顺序即视图顺序。每条路径相对工程文件所在位置保存；把 JSON 与其引用的图片一起移动即可重开。已有工程或成品目录会受到保护。
3. 先印校准条。使用最终纸张、打印机、驱动设置，以实际大小 100% 输出，关闭适应页面、无边距扩印和自动平滑。用尺量两端刻度中心间距 25 mm，在预定观看距离把镜片脊线与栅条对齐。用上方直线检查旋转角，倾斜查看哪一带全长最均匀、切换最同步。记下该行 LPI。若条带难区分，可增大条长或调整步长再试。
4. 在 JSON 内把 `lpi` 改为所选行，按需把 `calibration.step` 从 0.1 改为 0.01，重新做细调。把最终 LPI 留在工程内。按 `build` 生成交错 PNG、校准条、每帧数字重建和 `preflight.json`。打开重建图对照源帧；用同一组打印设置印交错图，移位对准后再贴合。

```sh
python proof.py init flip.json view-a.png view-b.png view-c.png --dpi 600 --lpi 50.2 --phase 0.125 --ridges vertical --order forward
python proof.py chart flip.json coarse-chart
python proof.py build flip.json final-proof
python proof.py check flip.json final-proof/interlaced.png inspection
```

| 工程字段 | 单位及约定 |
|---|---|
| `dpi` | 输出位图每英寸的像素数，72–2400。不要填写设备墨点规格。源 PNG 的密度标签不会改变输出栅格。 |
| `lpi` | 每英寸柱镜周期，1–300，可填十进制字符串。每视图每周期至少要有一个输出像素。 |
| `phase` | 以整个透镜周期为 1 的起始偏移。正值加到位置相位中，允许负数，按模 1 归一化。四帧时 0.25 相当于前进一个视图。 |
| `ridges` | `vertical` 为竖脊，横向变化、按列交错；`horizontal` 为横脊，纵向变化、按行交错。水平方案同时旋转校准条。 |
| `order` | `forward` 按源帧列表分配，`reverse` 反转分配顺序。变更顺序不会镜像帧像素。 |
| `calibration` | `side` 每侧候选数（1–12）、`step` 候选 LPI 间隔、`span_mm` 条带有效长度（50–250 mm）。两色条带至少各占一个像素，候选 LPI 均须为正。 |

## 细调时怎样选条长

每份成功导出的校准条均附有 `pitch-chart.json`，其中 `different_from_previous_px` 是本行与上一行在有效条长上发生黑白变化的像素个数，`scan_start_px` 和 `scan_step_px` 可用于直接重读成品。若两种候选在这段栅格上完全相同，程序返回 2，列出重复的 LPI 组。增大步长或条长再生成即可。标签的小数位数只表示输入精度。

以 600 PPI、50.2 LPI 附近的七行候选为例。在 0.01 LPI 步长下，50 mm 条长的相邻条仅相差 18–29 个采样点，250 mm 条长则有 575–588 个不同。数字差异能帮助选纸张与条长，实际切换效果仍需贴片观察。纸上印有判读指引。[条带报告](demo/proof/pitch-chart.json) · [对照测量](evidence/calibration-study.csv)

## 如何读回执

对像素中心位置 `x + 0.5`，计算 `((x + 0.5) × LPI / DPI + phase) mod 1`，乘以视图数向下取整得到视图索引。绘制端用公分母和整数增量累积，回读端重新从硬盘解码 PNG，用有理数直接求每条扫描线的索引，分别对比对应源帧的原始位置。反向时再以末尾索引减去所得索引。

- `wrong_pixels` 为所选扫描线上 RGB 数值不一致的像素数。完整覆盖本张样片的 936,000 个输出像素。相同内容区域在错误分配下仍会匹配，重复的相同帧无法从图像推断顺序。
- `view-*.png` 的空缺行列采用最近一条已采样行列补齐。`nearest_fill_mae_0_to_255` 把重建视图与完整源帧逐通道比较，可提示星点或帆索等细节损失。它不衡量镜片串扰、亮度或观察角度。
- `nominal_size_mm` 使用计划密度换算。PNG 只存整数像素/米，600 PPI 回读为 599.9988 PPI 属正常量化。缺失或过差的密度令预检失败。
- `check` 的退出码 0 表示尺寸密度和所有抽样像素通过，1 表示已生成含差异的报告，2 表示无效文件、配方或路径等导致无法执行。源帧与待检成品均按 PNG 文件头确认每通道 8 位，接受已将旋转烧入像素的正向图像。16 位源图请自行选择色阶并导出；原始低位可能含有视图差异。所有源帧合计最多 4800 万像素，校准条最多 2400 万像素。

## 重现与证据

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 python reproduce.py
python probe.py
python -B calibration_study.py
```

`reproduce.py` 在独立临时目录重画四帧、建工程、导出、重新打开 PNG/GIF，逐一比较本目录 16 个演示文件的 SHA-256，并把相位人为错移四分之一周期作为反例。字节比较使用上文锁定的依赖版本。样片全部由 [绘制程序](example.py) 原创生成。[需求与参照](STUDY.md) · [迭代记录](ITERATIONS.md) · [重建原始输出](evidence/rebuild.txt) · [回归测试输出](evidence/tests.txt) · [ImageMagick 解码](evidence/independent-decode.txt)

本次使用数字栅格校样。打印比例、耗材、贴合、观看距离、真实重影及视图切换仍需在目标机器和镜片上验证。

## 来源与使用条件

《South Shoal》四幅图及其数字重建均由本项目程序绘制，附带全部源文件。需求研究只链接原作者页面。校准统计与验证记录来自本项目运行。项目目录未单独声明源码与样片的再分发许可。Pillow 为外部安装的 MIT-CMU 许可依赖，文字渲染使用该库自带的默认字体。[Pillow 许可](https://github.com/python-pillow/Pillow/blob/main/LICENSE)

[独立审查、冻结源码与最终复验](reviews/README.md)
