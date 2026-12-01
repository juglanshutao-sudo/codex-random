# 阶段与验收记录

## V0 · 先检验可手算的反例

负责人在实现 GPX/CSV 入口前写下 [判据](experiments/PLAN.md)，执行 `python3 -B experiments/v0.py`。原始结果 [v0.json](evidence/v0.json) 显示模型中点 1797.5 秒，常量 1797 秒；经度 −180°，原始平均 0°；独立轨段的候选数分别为 1 / 0 / 2。实现需要分离钟差与漂移、保留段归属。

## V1 · 可复用的外业归档批次

以标准库实现明确时区的相机会话、单锚点误差增长、多锚点内部插值、带时间的 GPX 多轨读取和逐片证据。现场风格的原创样例中，数据缺口、重叠、无锚点、超出校准区间、误差窗跨边界各产生对应拒绝。公开 CLI 产生 [三份结果](evidence/v1-demo)，其中 3/9 条进入 GeoJSON。十个测试函数包含多组边界输入。[原始测试输出](evidence/v1-tests.txt)

从项目根运行：
```bash
python3 -B experiments/v0.py
python3 -B -m unittest -v test_clocktrail
python3 -B clocktrail.py --photos samples/photos.csv --anchors samples/anchors.csv --gpx samples/transect.gpx --out reproduction-01
```

负责人验证截至 V1。当前模型要求用户自行判断锚点是否抄错，轨迹质量也只用时间连续性、时间戳与无定位标记衡量。后续可对独立参考钟观测做留出检查，比较误差界能否解释时间偏差。空间绝对误差仍需独立真值。独立评审由协调方安排。
