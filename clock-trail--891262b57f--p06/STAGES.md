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

## V2 · 复现独立评审并修正判定边界

独立评审的原始命令、提交号与观察保存在 [review_workflows.md](reviews/review_workflows.md)。负责人使用评审输入原样复现，孤立点支持的 5 秒和预测的 5.0000005 秒发生错误匹配，observer 也在导出中消失。[修复前](evidence/v2-review/before.csv)

`clocktrail.py` 改以有理数表示插值中心与锚点误差，并导出整微秒展示值之外的精确余量。实际评审输入现返回 0/1，保留余量 1/2 微秒。真正处于整微秒的单点对照仍定位。照片扩展字段穿透至 CSV 与 GeoJSON，重名时显式映射；锚点元数据也随质量报告保留。[修复后](evidence/v2-review/after.csv) · [11 项回归输出](evidence/v2-review/tests.txt) · [边界与字段冲突测试](test_review.py)

## V3 · 检查未参与拟合的参考钟，并用实录轨迹检验空间插值

实现可选独立时钟检验表、精确残差区间比较、失败区间冻结、逐片失败 ID 和完整报告。以两个保留时钟参考检验三个锚点间区间；不把检验照片重新放入拟合。负对照仅变更一个观察值，限定影响所在区间。检查值均为合成，留出 GPS 位置来自公开活动实录。真实数据来源、原始文件指纹、点号以及离线提取方式见 [Ashland](samples/ashland/ORIGIN.md)。

`experiments/score_ashland.py` 从公共 GeoJSON 结果读回坐标，对照 8 个真实留出位置，并与保留前点的基线比较。中位差 5.764 / 19.852 米，最大插值差 16.962 米。观察到的是对原记录的偏差；现场实物位置和相机误差仍未知。[逐点距离](evidence/v3-distance.json) · [正对照](evidence/v3-ashland/quality.json) · [局部矛盾](evidence/v3-contradiction/quality.json)

负责人复验 `python3 -B -m unittest -v`，14 项通过。V1 实例工作流仍为 3/9。V3 精确源码通过复现正对照、负对照、逐点评分与示例哈希一致性核对；命令见 README。首次评审时的 V1 证据保持冻结。候选版本已提交协调方复审。
