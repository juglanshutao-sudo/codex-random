# P08 日值旗标簿独立评审

普通项目验收通过。评审者 `/root/review_data`，作者 `/root/p08`。本人只执行核查。版本 `0171a353bbe16ae5f6f86f3d2ca3ddcf9c62c266`，2026-12-01 UTC，Linux x86_64、Python 3.12.14。

## 数据与逐槽复算

重新下载 NOAA 州立学院站完整文件，大小 3,417,390 字节，SHA-256 为 `16fa1e1b0cea7449e907cb9401faf934847bd63bfa68b7fdd3aaf5c1bc1cfe94`。从该文件按 164、206、8178、8179、8181 行提取的原始字节与随附五行切片完全一致，切片 SHA-256 为 `fd68a6f14982746d0fb92f69b5f97c0e6527194a5e860967993d256c041b8482`。源站可能更新，重放时可用摘要确认版本。[NOAA 原始输入](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USC00368449.dly) · [版本及行号](../examples/source.json)

```sh
python -B flagbook.py examples/state-college.dly --out sample-review
python -B flagbook.py USC00368449.dly --out full-review
python -B -m unittest -v
```

实际在临时目录中保存、重开三份 CSV 和来源 JSON。五行切片输出与 `evidence/sample-v1` 的四份文件逐字节相同。评审逐个核对 148 个公历日的定宽原数和 M/Q/S 三旗，并用整数与分数算术分别复算全部 10 行的观测日数及统计值。1887-03 缺测日使降水仅 30 日合计 27.5 mm；1887-11 TMAX 的 all 为 30 日、8.0733 °C，screened 为 29 日、7.6241 °C；排除表明确定位 11 月 29 日的 QFLAG Z。1984-02 PRCP 为 29 日、127.1 mm。

全站实测标准输出为 `155086 daily rows, 10190 monthly rows, 905 screened exclusions`，退出 0。再次从 CSV 聚合得完整 9,817 行、部分 373 行，排除原因 896 个缺测和 9 个质量标记。源行数 12,657，选中 5,095 条要素月，余下 7,562 行跳过。

## 失败与边界

复制切片，在尾部再次插入首行。实测退出 2，报告 `line 6: duplicate station, month and element ('USC00368449', '1887-03', 'PRCP')`，磁盘无半成品目录。用同一输出名再次导出也退出 2；重开前次四个文件确认字节未变。五项项目测试通过，覆盖整月缺测、要素选择、轨迹量、推定零、日历填充和输入中断。

本次约定的单站、三要素、双质控口径、来源追溯及错误处理均得到核验，未发现阻断项。全站覆盖一座美国站点及本次固定版本。严缺测的完整月是项目自身统计口径，未作官方生产月值一致性推断。
