# 运行证据

## V0 · 安装修正与纸面舍入

先写 DESIGN 的三个可证伪条件，再运行独立脚本 `python docs/evidence/v0.py`。[原始输出](v0-output.txt)。两孔均复现四个表栏。图 1 若省略锥板修正，孔体积为 0.12044 ft³，较正确连续体积偏高约 46%。同一块底板在场孔和量器标定中是否存在，会改变应扣的空放砂，故数据模型增加了 vessel_setup 与裸锥称量。实现里保留并列的 DOT-41 舍入链。

用 curl 下载 [SDDOT 2024 手册](https://dot.sd.gov/media/23qptrdf/2024-sddot-materials-manual.pdf)，文件 SHA-256 为 `94c1393f13f80898d4e26ca42ec714f067b964ee5b1d254a45d796c3a11b7e9f`。PDF 图 2 是嵌入图片，pdftotext 仅提取到页眉。使用 `pdftoppm -f 183 -l 183 -r 155 -png -singlefile manual.pdf fig2` 后目视核对含水率为 **21.1%**，不是 OCR 误读的 214。两表的盒皮栏空白，转录保留 null，并明确使用表载含水率。这些值独立于本项目的标定示例。未现场测量校准容积或试孔。

## V1 · 批次和归档

执行环境 Linux，Python 3.12.14，标准库。编写公开表、裸锥标定、单位等价、同批局部失败、版本冲突和档案测试后，首次运行因尚无 cone 模块在导入阶段失败。实现后从项目根目录执行：

```sh
python -B -m unittest -v
python -B cone.py audit examples/calibration-day.json -o /tmp/calday.json
python -B cone.py audit examples/sddot.json -o /tmp/sddot.json
python -B cone.py reopen /tmp/sddot.json
python -B cone.py audit examples/exceptions.json -o /tmp/problems.json
```

实称批提供三次锥板、三次裸锥、三次量器称量。锥板平均 0.3 kg，裸锥平均 0.2 kg，砂密度 1600 kg/m³，样本变异系数 0.625%。现场放砂 1.9 kg，独立净砂闭合差 0 kg，含水率 10%，干密度 1800 kg/m³。等价英制副本同值。终端完整输出见 [calibration-day.txt](../../demo/calibration-day.txt)。成功的逐孔持续计算并不验证设备实际精度或施工合格性。

公开批归档重开返回 0，回读输入 SHA-256 为 `6093cb3d8c42a9a710d886431fcbfa9d2d4476048cee88e095925133cd573da1`。原输出与档案随仓附带。异常批返回 1，湿土、缺盒皮、错砂批、独立净砂不闭合、需超粒径修正与零净孔砂逐孔隔离；详见[逐孔实录](../../demo/exceptions.txt)。归档报告被改写时重开返回 2。测试运行原始记录见 [tests.txt](tests.txt)。

后续可按重复标定逐次留一重算干密度，显示哪些孔对同一组标定称量最敏感。该分析应保留共同锥板修正对分子、分母的联动，不应将试验离散程度解释为验收裕度。

## V2 · 复现离散失察

独立工作流审查指出，三次量器砂密度 200/1600/3000 kg/m³ 的 CV 为 87.5%，现场孔仍标为 computed。使用审查给出的数字重建 [dispersion.json](../../examples/dispersion.json)，在原实现中正常调用 `python -B cone.py audit examples/dispersion.json`，两孔均为 computed，见 [V1 实际输出](v1-extreme.txt)。由此在每个标定加入可选实验室限值，逐孔传递实得 CV、限值与判定。省略限值时标为待判，没有内置法定合格线。阈值的比较使用完整精度；“恰等于”列为界内。该判据仅决定复核提示。

## V3 · 单笔称量对干密度的影响

在修改实现前，用 DESIGN 中的独立手算值写入测试。首次运行出现 1 个断言失败和 3 个功能缺失错误；旧版标为 computed，且缺少 influence。实现后执行：

```sh
python -B -m unittest -v
python -B cone.py audit examples/dispersion.json -o /tmp/dispersion.json
python -B cone.py reopen /tmp/dispersion.json
python -B cone.py reopen demo/sddot.audit.json
python -B cone.py audit examples/sddot.json
python -B cone.py audit examples/exceptions.json
```

Linux / Python 3.12.14。16 项测试通过，见 [完整测试输出](v3-tests.txt)。新增对照测试实际从每组列表删除一笔原始称量，再从所有剩余原始数值按 V1 通道完整复算，与新版留一传播逐孔比对。含两种量器安装、两个测点共 30 个结果，绝对差都小于 1e-20 kg/m³。锥板同时用于量器与孔且两处放砂量相等时，修改修正量后影响相消；测试中六种剔除的干密度差均为零。

|实测程序输出|K12-A|K12-deep|
|---|---:|---:|
|原干密度 kg/m³|1800|1600|
|省略量器第 1 次|2587.5|2300|
|省略量器第 3 次|1012.5|900|
|最大绝对影响 kg/m³|787.5|700|

两孔并列最大来源均为 vessel[1]、vessel[3]，两孔均标记 review。缺少重复、某一假设使净砂非正、偏离独立孔砂闭合均有专门测试。实际终端输出见[极端批次报告](../../demo/dispersion.txt)；新归档回读的输入 SHA-256 是 `275a20ff2eccf43588960f4ed6e5dd8c14a6f53f99ced37f02fe0fa6ba186a53`。

公开表按新版复算的湿/干密度仍是 145.2/133.5 与 119.2/98.4 lb/ft³，且各孔显示缺重复原始称量和仅有发布标定值。[公开批次新报告](../../demo/sddot.txt)。同时用旧公开档案与 V1 时留存的实称批档案分别重开，程序按 v1 复算，两条命令均返回 0，输入 SHA-256 分别为 `6093cb3d8c42a9a710d886431fcbfa9d2d4476048cee88e095925133cd573da1`、`4e75ff14879e7433f098d9bf9468bd97576eff762b5b8dd42a0c22b3213f0ea9`。异常批依然返回 1。以上结果均为公开记录与构造记录的软件复核，离散性分析仅随已填称量变化。

## V3 复验修正 · 对称影响的最后一位

独立审查输入的湿土净重 1.87 kg，干基含水率 20%，故干土净重 1.87/1.2 为循环小数。省略第一、三笔量器称量引起的标定砂密度变化为 +700 与 −700 kg/m³，在该孔对应的干密度变化为 ±681.770833333333… kg/m³。初版 Decimal 中间计算输出 +681.770833333333333333333333 和 −681.7708333333333333333333332，只列了 vessel[3]。新增回归测试先实测失败，再以 SI 绝对分辨率 1e-12 kg/m³ 对带符号变化作统一十进制舍入。最大影响来源按该精度比较。

|量器第 3 次余重 kg|去第 1 次时的干密度差 kg/m³|去第 3 次时的干密度差 kg/m³|最大来源|
|---|---:|---:|---|
|1.8|681.770833333333|-681.770833333333|vessel[1], vessel[3]|
|1.79999999999|681.770833334957|-681.77083333658|vessel[3]|
|1.80000000001|681.77083333171|-681.770833330087|vessel[1]|

同一孔的现场质量换成 lb 后仍保留两个来源。分别将第三次余重调高或调低 1e-11 kg 后，上表两个真实微差方向均能区分。复验命令 `python -B -m unittest -v`，17 项通过，[测试输出](v3-tie-tests.txt)。实测独评输入导出为 v3 后重开，输入摘要 c9a6534eccab64d9bebe287f3aa8e32e29512515738999e38f702e68b4b1f0b5；旧的 v1 公开记录与 v2 极端算例按各自版本逐栏回验，均返回 0。
