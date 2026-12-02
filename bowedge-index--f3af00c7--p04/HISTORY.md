# 研发记录

1. 预注册。先固定 16 格、观测方式、判据和数值阈值。PROTOCOL.md 的 SHA256 是 62a0a3cb9406aacda4b7b5d67d90227df8583dd0003d9a68860b72f2d77a6601；在实施前已报批次负责人。
2. V0。首先用有界优化定位几何极大，独立卷积理想折叠确认驻点符号和量级。执行 python history/v0/kernel.py，原输出在 history/v0/kernel.txt。b 的两种解吻合到 1e−8，角为 42.02966°，向内系数约 0.765。当时尚未包含像素或反演。
3. V1。实现全流程分层射线、像素、峰检测、反演、积分对照和原始数据归档。evidence/v1/REPORT.md 由命令行生成；五项 unittest 的输出在 evidence/test-v1.txt。单次从终端导出的 JSON 位于 evidence/sample-session.json。16 格均通过预定数值有效性检查；半格平移在窄模糊时带来可见残差。几何权重、完整单峰和已知响应是本轮研究范围，待独立审查。
