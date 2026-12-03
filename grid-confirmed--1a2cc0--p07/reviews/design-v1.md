# 方格成绩单独立操作评审

对象为 609f174d 的 V1，评审者未参与实现。使用 Python 3.12 从 run.py 正常入口操作。查看了 README、research/references.md、adif.py、worksheet.py 和 run.py。参照中的 DXKeeper、LoTW 将“通联已确认”和“具体格有证据”区分开，以下评审据此逐条追查。外部参照来自项目文档；本次无真实账号或实物纸卡。

## 两次查卡与重开

在临时目录按 README 原命令运行 list 与两次 report。13 条演练记录列出 3 个地点/波段组合；选 DEMO0@FN31PR、2m 得到 7 格、0 格有证据，带 examples/cards-checked.csv 得到 7 格、3 格有证据。重新打开 grids.csv 核对 FN42 的 3 条历史，首联是记录 1 的 DEMO1，纸卡代表是记录 2 的 DEMO2；用输出纸卡模板再运行，5 个文件逐字节相同。另导入 LoTW 格式练习样本，3 格有证据，1 条排除或待补。给原 ADI 末尾多加一个换行后沿用旧纸卡表，退出 2，指出第 2 行指纹不匹配，目标目录未创建。

## 高优先级：LoTW 本台航空移动被列为地面证据

将下面两行存为 air.adi。运行 `python -B run.py report air.adi --at K1ABC/AM@FN31PR --band 2m --out fresh`，打开 fresh/grids.csv。实际 FN42 被记为有逐格证据，来源为 LoTW report。预期记录进入 review.csv，不能增加地面格计数。

```text
LoTW training fixture <PROGRAMID:4>LoTW<EOH>
<APP_LOTW_OWNCALL:8>K1ABC/AM<MY_GRIDSQUARE:6>FN31PR<CALL:4>N1ZZ<QSO_DATE:8>20260115<TIME_ON:4>1400<FREQ:5>144.2<MODE:2>CW<GRIDSQUARE:4>FN42<QSL_RCVD:1>Y<EOR>
```

实际独立输入还包含第二条 PROP_MODE=SAT 记录，卫星记录正确进入 review.csv。worksheet.py 的 site_of 使用 APP_LOTW_OWNCALL 识别本台，contact 的航空检查只取 STATION_CALLSIGN。请用同一归一化本台值执行排除，并为两种字段来源保留对照测试。这个错误会改变交给核卡员的成绩单，需优先修复。
