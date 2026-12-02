# Hydrometer Book｜发酵比重记录簿

Amber-14 的折光仪在 11 月 10 日读到 6.0 °Bx。结合发酵前的 13.0 °Bx 和这支仪器的校准样本，模型估计比重为 **1.006845**，比同日密度计实测值 **1.011** 低 0.004155。即使计入两台仪器的读数范围，残差仍小于零。表里的两批啤酒和校准样本都是为演示构造的；项目未采集实际啤酒样本。[完整输出](evidence/curves.csv)

![两批模拟啤酒的校正 SG、仪器区间与独立密度计读数](evidence/curves.png)

## 从现场问题到输入

2013-11-12，一位酿造者询问能否只用折光仪测终点比重，回复者说明小批量发酵反复用密度计取样会损耗酒液，并讨论如何用发酵前读数校正。2020-06-03，Brewer’s Friend 用户记录自己用折光仪追踪两次密度计读数之间的变化，因为每次要取约 250 mL。该讨论里另一位用户于 2020-11-11 询问两批原始浓度不同时，为何当前 °Bx 更高反而算出更低的 SG。本工具把每次复测绑定到所在批次、初始读数和仪器。[2013 年提问及回答](https://homebrew.stackexchange.com/questions/10913/can-a-refractometer-be-used-for-testing-final-gravity) · [2020 年实际工作流](https://www.brewersfriend.com/forum/threads/refractometer-calculator-which-one.13130/)

## 使用

目录 `hydrometer-book--7e91ac--p08/`，负责人 P08。Python 3.10+，在 3.12.14 验证，核心 CLI 和测试仅依赖标准库。CSV 为 UTF-8，允许 BOM、带引号的批次名及乱序时间。先把完整结果写入新文件。

```sh
python3 -B hydrometer.py demo/calibration.csv demo/book.csv > /tmp/beer-curves.csv
python3 -B -m unittest -v
# 可选重绘，需 matplotlib 3.10.8
python3 -B plot.py /tmp/beer-curves.csv /tmp/beer-curves.png
```

| 输入模板 | 如何填 |
| --- | --- |
| [校准 CSV](demo/calibration.csv) | 每支仪器、每份未发酵麦汁一行。零点先用水调好。`raw_brix` 是折光仪的未修正 °Bx，`ref_plato` 是同一样品校温后密度计的 °P。`raw_err`、`ref_err` 是相同单位的绝对误差半宽。水样不能估计乘数。 |
| [批次 CSV](demo/book.csv) | 每批最早一行用 `original` 标明发酵前读数，之后每行 `fermenting`。两者均填折光仪原始 °Bx 与误差半宽。每批从始至终使用同一仪器。时间写明秒和时区，例如 `2026-11-03T12:00:00+08:00`。 |
| 可选密度计 | 同一时间的发酵样本密度计读数写 `hydro_sg` 及 `hydro_err`，单位为无量纲比重。密度计应按其校温和消气要求处理；未实测时两列均留空。 |

表头中文解释见上表，实际导入使用模板中的英文列名。输出按批次和 UTC 时间排序。校准失败或输入无效时退出码为 2，诊断写入 stderr。代码先核全表再向 stdout 写任何数据；shell 的重定向本身会先清空目标，重跑应选临时文件。

## 估计与比较

对每个未发酵标准样本，真值比率满足 `raw_low / ref_high ≤ WCF ≤ raw_high / ref_low`。用同支仪器各样本的交集估计一个共同的麦汁校正系数 WCF，交集中点作为代表值。交集为空时报告冲突样本。该方法假定仪器零点和麦汁成分允许使用同一乘数；若换仪器或校准条件，应新建 meter。

使用 Novotný 线性模型，O 和 C 分别是原始和当前未修正 °Bx。校准乘数在两次采样之间是同一个量。

```
SG = 1 + (0.006276 C − 0.002349 O) / WCF
残差 = 模型 SG − 实测 SG
```

难点一是重复使用 WCF 的相关性。先对分子取界，再在正的 WCF 两端求极值；不把两次校正作为两个独立误差。难点二是比较看似接近的两次读数。把两个仪器区间相减得到残差上下界，正负都可能时标 `overlap`；完全为正或负时分别标 `above`、`below`。无独立实测标 `unmeasured`。内部使用有理数，输出六位小数，下限向下取整，上限向上取整。

色带表示给定模型及仪器界内的可行值。点线只连接实际取样。区间没有纳入回归模型偏差、温度误差或配方差异，无法解释为置信区间。模型适用于采用原始麦汁作基线的普通发酵啤酒。加糖、兑水、混批会改变基线。单次偏离需要复测、检查测温及校准。该分析不能据此判定发酵已结束。

## 参照与能力边界

- Petr Novotný 在 2017 年发表用于发酵过程中跟踪的折光校正研究。这里使用其线性系数；二次模型与极端高浓度配方的性能未比较。[作者研究说明](https://www.diversity.beer/search/label/refraktometr)
- BrewingComputations 的 `convNovotnyLinear` 将两个原始 °Bx 分别除以同一校正系数。以此核对符号、量纲与系数；本项目独立实现了有理数区间传播和批次日志。[实现对照](https://github.com/m-schmidt/BrewingComputations/blob/master/Refractometer.hs)
- Brewer’s Friend 的校准说明推荐比较多份未发酵麦汁和独立密度计。这里用输入的 °P 与各样本读数区间做校准，一致性依赖所填误差界。没有自动估算仪器分辨率。[操作方法](https://www.brewersfriend.com/how-to-determine-your-refractometers-wort-correction-factor/)
- Top-Down Brew 说明 Novotný 可用于进行中和结束的发酵；Malzknecht 算例中，校正后 12.5 和约 5.77 °Bx 得到 SG 1.00685，作为模型舍入核对。[适用说明](https://topdownbrew.com/RefractometerCorrection.html) · [算例](https://malzknecht.de/braurechner/refraktometer-rechner/)

## 阶段与验收

| 阶段 | 实作、验收证据和剩余问题 |
| --- | --- |
| V0 | 独立运行 `python3 -B spike.py`，13→6 °Bx、WCF 1.04 得到 SG 1.00684519，五位小数与发表算例吻合。初次手写预期末位错写 4，按完整小数进位后改为 5。[输出](evidence/v0.txt) |
| V1 | 两批七次复测全流程、共同 WCF 边界、多次校准约束、三态密度残差、静态曲线和错误诊断。8 项测试覆盖公开算例、穷举角点、零交集校准、时区重合、缺失基线、非法数据、无实测与导出重放。等待独立复核。[测试记录](evidence/v1-tests.txt) |

代码、图、测试和模拟数据由本项目生成。参考作品仅用于核对方法与事实，未导入其实现、数据表或媒体。Python 使用 PSF 许可，选装制图依赖 Matplotlib 使用其项目许可。

### 同日复测与实测不确定度

V2 修正 UTC 年份的 ISO 导出与同日刻度，使用随时间跨度改变精度的日期轴。图例从全部批次汇集。V3 把比重计实测区间随中心和残差一并导出；图中叉号的上下误差棒对应 hydro_low、hydro_high，阴影对应校正估计的仪器区间。旧版仅含中心的 CSV 仍可以绘制实测点。[重建图](evidence/curves.png) · [逐行数据](evidence/curves.csv) · [独立评审](reviews/)
