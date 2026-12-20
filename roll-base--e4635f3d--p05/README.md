# 整卷同底 · Roll Base

用同卷的两处空白片基和一个近中性物体，锁定彩色负片翻拍的相对密度参考。摄影档案员可以先看接触表，定位到有问题的帧、颜色通道和原扫描坐标，再决定调整显影范围、换参考区或重扫。入口是本地命令行 `rollbase.py`，运行过程不上传照片。

![三帧校准接触表](evidence/control/contact.jpg)

真实样本的[正片接触表](evidence/field/contact.jpg)、[片基取样位置](evidence/field-map.png)、[16 位正片](evidence/field/positive-01.tif)与[通道位置清单](evidence/field/locations.csv)均已随项目交付。

## 用一卷真实底片走完整个流程

Kodak Gold 200 同卷的第 13、17、18 帧分别是谷仓、向日葵和剑兰。随附三张线性 RGB16 TIFF、九份分色相机 RAW 的来源与校验值，以及从取样到撤销例外、重开配方的操作记录。把第 18 帧的密度跨度单独调宽，再旁路第 17 帧，可以直接比较同卷其余正片。CHECK 提示挑片者复核相对密度和扫描范围。浅灰墙面只作近中性代理，本单没有色卡或绝对色准测量。[同卷 RAW 与授权](workorder/gold200/SOURCE.md) · [走卷命令、成品与独立复验](workorder/HANDOFF.md)

## 三分钟复验

使用 Python 3.11+。在本目录执行，导出目标须是新目录。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python rollbase.py list examples/field.json
python rollbase.py export examples/field.json field-proof
python rollbase.py export examples/control.json control-proof
python verify.py
```

测试环境为 Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0、tifffile 2026.11.26。示例输入已解码，可离线挑片。重新转换公开 NEF 另用 rawpy 0.28.0。

## 自己的一卷

用相同背光、曝光和解码设置导出各帧的线性 RGB TIFF，保留未曝光片边。每个 TIFF 一帧、无 Alpha、无旋转标记、无符号 16 位。`--linear` 表示操作者已确认线性响应，软件无法从像素可靠推断伽马。无压缩或 Deflate 适合交换，某些其他 TIFF 编码需要安装 `imagecodecs`。

下面可直接用内附三帧试做。`map` 生成带源像素坐标的负片图，可在普通看图程序中读位置。矩形依次输入左上角 x、y、宽、高，原点在左上。分辨率以 `list` 为准。

```sh
python rollbase.py init examples/control my-roll.json --linear
python rollbase.py map my-roll.json 01 scan-map.png
python rollbase.py set my-roll.json 01 --base-a 15 2 33 10 --base-b 144 2 30 10 --neutral 76 52 20 16
python rollbase.py set my-roll.json 01 --crop 1 17 198 101
python rollbase.py set my-roll.json 02 --crop 1 17 198 101 --check 15 2 33 10
python rollbase.py set my-roll.json 03 --crop 1 17 198 101 --check 15 2 33 10
python rollbase.py lock my-roll.json
python rollbase.py export my-roll.json proof-1
```

`--check` 是该帧独立的片边核查位置。打开 `proof-1/contact.jpg`，02 的 G 通道片边与整卷基准不符，03 有 1221 个 R 通道饱和像素。`locations.csv` 给出每个标志和通道的像素数及首个原图坐标。`flags-NN.tif` 的每个通道是 8 位位掩码，同一像素可以带多个标志；解码表在 `report.json`。`rescan.csv` 保留须复核、重扫或被操作者旁路的帧。`CHECK` 中的 `output_white` 提示调整 `--span`；`RESCAN` 指输入扫描触及数值端点。

可从成品中的配方重开。下面把 02 的核查区移到其较干净的右片边，给它单独设通道增益，并旁路 03。旁路帧仍可在接触表中定位，正片不进入新的交付目录。

```sh
python rollbase.py set proof-1/recipe.json 02 --check 144 2 30 10 --gain 1.1 1 0.95
python rollbase.py set proof-1/recipe.json 03 --bypass on
python rollbase.py lock proof-1/recipe.json
python rollbase.py export proof-1/recipe.json proof-2
```

如误选片基，把 `--base-b` 设为 02 的 `15 2 33 10` 再 `lock`，将收到两处源位置和 `disagree in G`。用 01 的 `144 2 30 10` 替换后可重新锁定。每次 `set` 都将配方转回草稿。启用的帧若缺失、摘要不符或无法解码，导出会终止并清理本次部分产物。明确旁路的帧若遇到这些问题，接触表保留占位，报告保留原因、入卷摘要和实际可读的摘要，测量值置空。恢复相同 TIFF、解除旁路并重新锁定后，可以再与原版比对。归档请连同源 TIFF 保存相对目录关系。

## 从诊断到单帧试调

真实案例中的 `output_white RGB` 表示这帧的稠密区域超过当前密度跨度。用下列命令生成同一裁切区的左右对照。洋红标识映射到白点以上的区域，图下分别给出 R/G/B 计数。对照使用完整 16 位输入计算后缩略，数值可在导出后用位掩码核对。

```sh
python rollbase.py trial examples/field.json 01 trial-01
python rollbase.py export trial-01/recipe.json adjusted-proof
```

![实拍高光调整前后](evidence/field-trial/comparison.jpg)

试调按最易溢出的通道求跨度。每个通道对裁切内的原始码值统计直方图，保留 99.95% 像素对应的密度范围，向上取整到 0.001 OD；默认仅扩大跨度。扩大跨度会压低同帧中间调，因此保留原配方供目视对照。也可传 `--span 1.4` 手动比较。选中方案后从试调目录的 `recipe.json` 导出整卷，只有该帧使用新的跨度；`set 配方 帧号 --shared-span` 后 `lock` 可回到整卷设置。传感器端点仍计入原始通道诊断。

真实照片的跨度由 1.150 调到 1.308 OD，R/G/B 高光越界从 1157/1824/2801 降到 0/0/164。调整后的蓝通道占裁切的 0.0495%，低于挑片汇总阈值，164 点仍逐像素保留在遮罩。[试调实测](evidence/field-trial/comparison.json) · [调整后接触表](evidence/field-adjusted/contact.jpg) · [完整输出](evidence/field-adjusted/)

## 测量与边界

片基样本剔除任一通道触及端点的 RGB 像素。每块至少 16 个有效像素，逐通道端点占比上限 2%，片基块内第 95 和第 5 百分位的 OD 跨度上限 0.085。两块各取中位数，逐通道差大于 0.045 OD 时拒绝锁定，通过后等权平均。两块同时受均匀污染可能通过检查，应由操作者确认取样材质。

令 `B` 为片基，`T` 为归一化线性透射读数，`D = −log10(T/B)`。取中性物的各通道 OD，中位通道为锚，对另两通道施加增益。整卷使用同一密度跨度 `--span`，可再用 `--gain` 对单帧微调。正片在限定范围后以 sRGB 显示曲线编码成 16 位 RGB。报告按裁切范围计数，原始端点为 ≤1 或 ≥65534，超片基为高出 4%，映射高端越界与编码后为零的黑端另行计数。单通道黑端达到裁切面积 5% 且至少 8 点，或占满整个裁切时，报告 `output_black` 并提示复核片基、裁切与扫描曝光。少量孤点仍进入位置表。这个挑片阈值是操作约定。达到本帧 0.1% 的传感器端点触发重扫提示，其他被记录的零星像素可查看位置表。片边检查单独判定。

RAW 示例保留相机 RGB 原色，程序仅在通道密度调整后施加 sRGB 传递曲线，未进行相机到 sRGB 的色度变换。正片 TIFF 的描述记录此情况，交付不嵌入 sRGB ICC。对有色度管理要求的工作应先获得扫描仪或相机的表征数据。

这是挑片用的相对密度反转。显色取决于光源、片种、褪色与中性区判断。公开样本用车头中间格栅近似中性，未使用色卡；本例 `output_white` 的 R/G/B 各有 1157/1824/2801 像素。输入是经过线性平均的缩样，更小的原始传感器坏点或剪切可能被平均掉。jjbraun 的公开 NEF 只提供一帧。该例保留作历史对照；本工单的同卷工作流另使用 DhaliwalX 公布的三帧 Gold 200。

## 阶段与实测

| 阶段 | 目标与实现 | 实测与保留问题 |
|---|---|---|
| V0 | 用已知透射比和公开照片检查核心密度关系，比较两处片基。 | `python evidence/v0.py` 的半片基三通道均得 0.301030。真实片基两处相差约 0.012 OD。[原始结果](evidence/v0.json)。单一算式尚不能识别坏采样。 |
| V1 | 完成锁定、污染拒绝、逐帧裁切与旁路、16 位导出、接触表和可重开配方。 | `python verify.py` 实跑错误区域、更换基准、三帧隔离、源变化中止、单帧例外，并验证重开配方的四份正片逐像素相同。[实测记录](evidence/v1.json)。公开实拍的跨卷色准与大规模扫描速度尚无测量。 |
| V2 | 复现独立评审的 32×32 输入，使黑端大面积出现时在接触表、JSON 和 CSV 同时报出通道和复核方向。 | 512/512 黑像素由 OK 变为 CHECK，1/512 继续 OK，512/512 恰等零密度也触发 CHECK。基准三帧仍为 OK/CHECK/RESCAN。[旧接触表](evidence/black-regression/before.jpg) · [新接触表](evidence/black-regression/after.jpg) · [复核清单](evidence/black-regression/rescan.csv)。 |
| V3 | 将真实高光报告转成可比较、可重开的单帧密度跨度；为扫描日常保留同卷其余色调。 | 首次试调、重新导出与再次打开后的像素已复核。三帧批内试调只影响目标帧，恢复整卷设置后该帧也与原输出逐像素一致。[最终回归](evidence/v3.json)。尚无真实多帧同卷及色卡验证。 |

## 三个参照

- darktable negadoctor 提供片基取样和曝光控制。本工具记录两处片基的位置、通道离散度和差异，缺少 darktable 的相纸显影与全套暗房控制。[darktable 手册](https://docs.darktable.org/usermanual/5.6/en/module-reference/processing-modules/negadoctor/)
- RawTherapee 5.9 的 Film Negative 支持非 RAW 输入。本工具将交换格式限定在线性 RGB TIFF，记录可重复的输入摘要，RAW 解码需要外部步骤。[5.9 发行说明](https://rawtherapee.com/downloads/5.9/)
- FilmLab Desktop 提供文件夹联看、批处理与单图微调。本工具保留整卷基准和每帧例外，用带位置的 CSV 和逐通道位图交付检查结果，选区通过源坐标图和终端输入。[桌面版手册](https://www.filmlabapp.com/guide/desktop-manual)

## 来源、许可与参与者

真实照片由 PIXLS.US 用户 **jjbraun** 提供，原帖对 `10-1.NEF` 明示 CC BY-SA 4.0。`examples/field/10-1.tif` 和基于该照片制作的示意图、接触表、正片及遮罩均沿用 **CC BY-SA 4.0**。派生处理含线性解码、缩样、裁切、负片反转和标注。许可与重建步骤见[照片来源记录](examples/FIELD-SOURCE.md)。三帧控制样本由项目脚本确定性生成。真实需求背景来自作者对负片色偏和片基取样的讨论。[讨论原帖](https://discuss.pixls.us/t/negadoctor-neewbie-asking-for-help/43407)

本次实现、试验、检查与说明由批次项目负责人 `/root/p05` 完成。`/root/bench` 独立评审，构造并定位大面积黑端漏报；`/root` 负责立项、批次协调及版本冻结。jjbraun 提供公开照片。
