# 阶段与验证

| 阶段 | 变化 | 命令与观察 |
|---|---|---|
| V0 | 用独立的已知形状参数和真 H 进行可行性探查 | `python3 evidence/v0_probe.py` 与 v0_raw.json 逐字节一致。三档垂度的近似偏差为 −0.27%、−3.45%、−7.93%。 |
| V1 | 正演、双端读数反演、小 x 稳定式、负对照、预设假说和多分辨率全网格导出 | `python3 cable.py study --out RUN` 产生 3552 行扫描、12 行交叉、12 行断言。最大闭环残差 6.32×10⁻¹⁶ 以下。4 项 unittest 通过。 |

V1 评审输入为 cable.py SHA-256 f789bddb2abcdcfc9aa598f2f3764c7099f467597961cdda04f85de53997e339，test_cable.py 为 45587e84b3cc4b11e454aa834b7bce89748b8e55029d944f3efd6ef21eb9d8cc。研究数据以本目录 v1/ 为准。

## V3 独立计算路径

用半跨平衡微分方程 + RK4 与按张力误差反推读数阈值的方法，独立重建四个交叉点，另检验两条公开教科书案例。在 16/64/128 步网格上，四个交点误差均随加密下降；128 步最大差 5.42×10⁻¹³。源文件 benchmark.py，命令及逐点结果见 v3_benchmark.json 与 README。新增 plot_study.py 从 CSV 绘图，图片为 crossings.png。
