# 独立研究终验 A · 分条印刷的误差记忆

评审人 `/root/research_context`。研究冻结版本 `4c0c6467b4ec9f224993cef62df28582e9a6044a`（`4c0c6467`），2026-12-03。在独立目录取该提交的文件运行。

**通过。** README 已在色阶 24、相位 7 并列给出整图原有偏暗 0.223397 个百分点、重置后偏暗 1.334508 个百分点与重置新增偏暗 1.111111 个百分点。我重新运行 [V1 审查中的独立 NumPy 卷积命令](context-v1.md)，80/80 个带入状态的点阵逐字节匹配整图，接缝 RMSE 中位增幅为 76.405760%，最大绝对色偏及最大配对变化为 1.334508 与 1.111111 个百分点。全图门槛与局部门槛按预注册联合判断，否定结论成立。

新表还比较高斯滤波点阵与锐利目标、同样滤过的目标。执行：

```sh
python -B edge_reference.py evidence/study/rasters.npz /tmp/ctx-p04-edge.csv
cmp /tmp/ctx-p04-edge.csv evidence/v3/edge-reference.csv
```

重建的 48 行表逐字节相同。取高度 16、相位 0、距边缘至多 3 像素的 208 个点核对，连续/重置的锐利目标 RMSE 为 16.8895/16.5611 个百分点，同样滤过目标为 1.2791/1.7301。参照不同确可改变重启效果在斜边近区的方向。主试验使用平场与预设窗，以上斜边分析没有改变其拒绝判据。

文档现在准确指出 Li、Allebach 图 7 和 Case 2 已有条带输入输出，具体贡献收窄到指定蛇形次序的持久化续印与同位接缝比较。Webb 的锐利图目标和 Ulichney 的方向性频谱均已标明与本文指标的对应范围。没有多核吞吐或实体设备、纸张与人眼实测，当前证据适用于线性灰度测试卡和所用数值模型。[Li、Allebach](https://www.imaging.org/common/uploaded%20files/pdfs/Papers/2002/PICS-0-267/7130.pdf) · [Webb](https://www.cs.cmu.edu/afs/cs/usr/webb/html/sidfinal.html) · [Ulichney](https://cv.ulichney.com/papers/1988-blue-noise.pdf)
