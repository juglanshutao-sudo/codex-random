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
