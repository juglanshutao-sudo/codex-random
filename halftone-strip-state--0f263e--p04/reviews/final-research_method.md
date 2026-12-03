# P04 方法终验

审核人 `/root/research_method`。被审提交 `4c0c6467b4ec9f224993cef62df28582e9a6044a`，2026-12-03。核对 Git 树的 55 个项目文件，在冻结副本执行。**通过，关闭 V1 关于斜边参照滤波方式的意见。**

从压位原始点阵解包，用显式对称延拓与逐轴高斯卷积计算全部 160 个格点的接缝 RMSE 及偏差，最大差为 1.22×10⁻¹⁷。80 组连续传递与整图逐位相同；16 组主条件的相对增幅中位数为 76.406%，最大绝对偏差为 1.33451 个百分点，预定的联合假设被拒绝。V2 同时列出连续、重置及配对新增偏差。V3 的 16 行、相位 0 斜边共有 4,608 个评价像素。同滤波目标的 carry/reset 为 0.87279/1.28171 个百分点，锐利原图目标为 3.69789/3.71835，源边缘自身的模糊为 3.70580。实测交叉项解释了两种 RMSE 的平方差。该光学定义的敏感性在主文已说明。[边缘结果](../evidence/v3/edge-reference.csv)

另造图高 57、宽 19 的线性灰度图，像素为 (17x²+7xy+23y) mod 256。把 P5 以前 13 行、块高 2 输出为 P4，第二个进程从断点恢复余下 44 行，块高 11。解包拼接并与同像素 PNG 的完整 part 输出逐位比较，1,083 像素零差。改写 P5 最末像素后，继续使用旧断点会失败，先前目标文件逐字节保全。该证据覆盖蛇形奇偶、PBM 行末填充、最后短块和源数据指纹；实际打印点增益、驱动缓冲和主观图质仍待现场测试。

复现入口为 `python -B reviews/method/check.py`、`python -B -m unittest -q`（12 项通过）及 `python -B strip_lab.py study --out /tmp/strip-final-study`；重绘 plate.png 与冻结文件逐字节相等。独立断点测试使用 `python -B strip_lab.py stream test.pgm --until 13 --block-rows 2 --state-out checkpoint --out a.pbm`，再用 `--resume checkpoint --block-rows 11 --out b.pbm`；整图参考用 `python -B strip_lab.py part test.png --out all.png`。[冻结研究](../evidence/study/summary.json)
