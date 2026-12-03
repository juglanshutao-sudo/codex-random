# P07 卷边拆检簿独立终验

批次 20261202-f76466f912，独立评审任务 /root/qa_field，角色 external。评审基线 `8f2491b1d27456e38a33b428407cf0fb0b8757a2`，项目目录 `seam-teardown--f76466f912--p07`。

**结论为通过，V3 数值导出阻断已在 V4 复验关闭。**

| 版本 | 现场复现与处理 |
| --- | --- |
| d36d2de4 | 用 2 mm 罐身钩、80 mil 盖钩、10 mil 板厚、0.2 in 卷边宽，算得 −0.794 mm。JSON 正确，points.csv 和 sample_minima.csv 将负号前加单引号，两处都无法当作十进制数复核。位置为 seam.py 的 csv_text 与 archive，影响为导出的负计算值。已交 /root/p07 修复。 |
| 8f2491b1 | 同一原始计划、同一模板录入、同一负值反例重开归档。两项 CSV 数值均为 -0.794，Decimal 直接读取与 JSON 一致。另以仪器代号 @operator77 和误填的原始读数 -1 复核，文字工作表做转义，原 CSV 和 JSON 保留原文本。 |

- 自拟双罐从 template 取空表后录入，整表混用 mm、in 与 mil。千分尺两处并列最小 0.476 mm，光学两处并列最小 0.254 mm，光学读数恰在规格下限时通过。并列位置均保留角度、读数行和相应仪器，计算项保留盖材证书。
- 光学零值、另一处缺测与错误罐号同时出现时，零值仍入最小值，覆盖为 1/2 partial，问题包含 LIMIT、MISSING 与 UNASSIGNED。两位置均重复时覆盖为 missing。上述场景与负数、文字场景的归档均逐字节验证原始计划、CSV 和输入散列，解压后重新执行 inspect，ZIP 字节一致。
- 审读按计划测点与来源归组、单位换算、minimum_for_can 及 CSV 序列化。最终版 13 项项目回归通过，独立脚本退出 0。旧结果另存于 [V3 复现日志](v3-reproduction.log)。

[执行环境、命令及原始输出](verification.log) · [独立复验脚本](reproduce.py.log)。从批次仓库根目录，可对对应冻结版本的项目文件运行下列命令。脚本只写临时目录。

```sh
python3 -B _lab/batches/20261202-f76466f912/reviews/P07/external/reproduce.py.log seam-teardown--f76466f912--p07
```
