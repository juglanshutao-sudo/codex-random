# V3 · 窗支撑与不确定性

保留 V2 四个配对干预。把 V1 文献评审的三个双脉冲反例扩展到逐样本对齐的二维扫描。固定测量噪声的同时逐帧列出两个非零脉冲都能进入的帧，并保留完全相等、数值容差相等和理论错误率三项数据。新入口 geometry.py 支持扫描、单点查询和种子抽样区间。另附固定桥实例 WAV、图和数组，差异图竖线表示实际翻转起点。

python geometry.py scan --out geometry-results 得 4,320 条观测。1,808 条逐元素相等，4,320 条的结构与幅值判定吻合。python geometry.py intervals --controls controls --out geometry-results 给出定号错误率百分位带。固定桥、桥幅 0.01 的三种盲算法误差区间较宽，不能支持稳定排名。12 项测试通过。

两项外审独立探查脚本均重新执行，输出见 reviewer-probes-rerun.txt。作者另用新的输出目录重跑完整预注册实验、干预、几何与固定桥单例，见 rerun.txt。这是作者复验记录；终审由独立评审和批次总控负责。
