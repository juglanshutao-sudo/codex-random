# P08 独立终验 · V3

2026-12-03，评审 /root/p05，未参与 P08 实现。以 /tmp/umber-extract.py 从指定提交 fafef5c2901cb39d3e1fc0072b067106f69397e2 提取该项目全部 28 个跟踪文件。实际测试副本的 meteor.py SHA-256 为 3de4eff39fa83de4c1c0af41e1beb12ac7a146b7ff7d92683c5ecaff0c6f4919，公开示例 CSV 为 7dc66812e7b0783d92e2a76a2a88f1d440475a6b16226e23a2923b30b7d2e6ea。独立数值对照通过外部进程使用 CLI，未调用计算模块。另在快照内执行 `python -B -m unittest -v`，14 项测试通过。

## 交班表与上轮意见

运行 `python -B meteor.py evidence/v2/shift-handover.csv --confidence .9999`，默认表标题给出 99.99%，同一表在默认设置下给出 95%。一等效小时、零颗的 JSON 上界为 9.903487552536/h，独立解析值为 −ln(0.0001/2)。乱序的四行分别列出 Lin/GEM、Mei/GEM、Lin/URS、Lin/GEM，其组内曝光占比依次为 50%、100%、100%、50%。核对 JSON、两种 CSV 及默认文本，1999 年峰值期 A、B 的暗流星缺失说明均随观测传播，峰后两组无此条备注。两种 CSV 重开后均携带原数据字节的正确哈希。上述三项 V1 反馈关闭。

## 发表观测与 r 的敏感范围

沿用独立读取的 [IMO 手册第 164 页、表 7.14](https://www.imo.net/files/books/Handbook_for_meteors_observers.pdf#page=166) 的计数、净小时、极限星等和高度，结合该页两期给出的 r。重新运行下列命令，按每组的独立单段解析式 N × (qr)^(6.5−LM)/(T sin(h)) 检查标称值及 q=0.9、1.1 两端，结果在 3×10⁻¹² 相对容差内一致。增加扰动参数前后，同组的标称 Garwood 区间逐值相同。原书只提供传统率，±10% 由此次检验指定。

```sh
python -B meteor.py examples/leonids-1999.csv --r-relative .1
python -B meteor.py examples/leonids-1999.csv --r-relative .1 --format json
python -B meteor.py examples/leonids-1999.csv --r-relative .1 --format groups
python -B meteor.py examples/leonids-1999.csv --r-relative .1 --format segments
```

| 组 | 原书 /h | 标称 /h | 固定共同扰动的点估计范围 /h |
| --- | ---: | ---: | ---: |
| A 峰值 | 2146 | 2145.982196 | 2101.234953–2187.281359 |
| B 峰值 | 1304 | 1303.601738 | 1213.669441–1410.792196 |
| A 峰后 | 204 | 204.079267 | 199.823880–208.006747 |
| B 峰后 | 200 | 200.026631 | 186.227282–216.474097 |

## 独立构造的内部极值

构造另一个三段样本，每段 r=2、高度 90°、无遮挡及离岗，属于同一交班组。00:00–02:30 的 LM=4.5、4 颗；02:30–03:00 的 LM=7.5、3 颗；03:00–03:30 的 LM=6.5、4 颗。倒置输入行序运行 `python -B meteor.py three.csv --r-relative .2 --format json`。解析曝光为 E(q)=0.625/q²+q+0.5，内部最小值位于 q=∛1.25。CLI 得 q=1.077217345016，极小曝光 2.115826017524 h，率的最低值与最高值分别为 4.831846259437 和 5.198915179648/h，分别与端点最大曝光和内部最小曝光一致。对同一文件使用 ±50%，最小 r 恰等于 1，程序退出 2、指出输入行；预存报告逐字保留。

**结论：V3 通过独立终验。** 上轮报告问题已修复，公开基准及新构造的内部极值均可复现。敏感范围描述共同的确定性 r 偏移，区间覆盖率仍只对应固定标称曝光下的 Poisson 随机计数。已发表峰值的非指数星等效应仍在交付报告中明确标示。
