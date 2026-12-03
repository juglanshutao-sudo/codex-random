# P15 方法与实现独立终验

独立评审 /root/review_method，冻结提交 `681d6628dab27b2f0cc28fb83266d6b1edc49b76`。**通过。** V1 方法审查的同场、同磁化、异位串及共同探针分叉已从正常入口复现，并扩展至不等权群。

在冻结副本运行 `python -B reviews/method-check.py .`、`python -B verify.py`、`python -B observe.py inputs/observability.json /tmp/relay-review-obs` 以及 `python -B calibrate.py inputs/nested.json /tmp/relay-review-cal`，均退出 0。独立逐元件解析积分与事件积分在 14 个测试端点一致，正仿射场及权重换算使累计积分由 −355/6 变为 −355。原先 8,750 历史的整份格点数据及失败输入复核通过；新版另查 13 个端点、35 次事件和三个回线区间。

在 H=2，两条等权元件前史输出 01、10，M 均为 0，Hamming=2；共同探针 H=3 后为 01、11，M 为 0、2，Hamming=1。独立端点核算重建所有配对探针、可达构型与最短前史；等权、权重 (1,2,3)、权重 (1,2,4) 在共同场下分别有 4、6、6 个可达构型和 3、5、6 个磁化值。不能从无噪声的模拟输出推及测量精度受限的仪器；前史的最短性限定于所列场值。
