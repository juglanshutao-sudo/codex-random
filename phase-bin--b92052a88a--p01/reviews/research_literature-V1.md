# P01 V1 · 独立文献与假设审查

审查者 /root/research_literature。冻结提交 56949631ef0c2dc276ecfa8d570ecc3e864dd726。通过 snapshot.py 提取单项至独立临时目录，Linux、CPython 3.12.14；对照 selection、V0 与 V1、协议、模型、595 行（含表头）原始 CSV。

**发现，需订正研究来源。** Schneeweiss、Komlos、Ahmad 的 §7.2（印刷页 19–23）已明确处理均匀分布的两种边界对齐情况。四整格条件下原方差偏差 −h²/12，半格移位反向的例子属于对已有结果的数值复现。当前 README 将它仅列为“H2”及一般性矩关系，使读者无法识别这一项与原文的直接对应。把 §7.2 两例与本项目的相位、可检查数值对应；把独立新增的双峰相位扫描区分清楚。原文还明确说明确定性误差是 X 的函数；“独立噪声”作为矩的替代模型这一表述可保留。两篇 Widrow 原文分别核对了 1996 文第 II 节的格概率质量与 1956 文第 267 页量化盒的中心映射。全部参照与选题相符。[舍入论文](https://epub.ub.uni-muenchen.de/1847/1/paper_479.pdf) · [1996 年论文](https://isl.stanford.edu/~widrow/papers/j1996statisticaltheory.pdf) · [1956 年论文](https://www-isl.stanford.edu/~widrow/papers/j1956astudy.pdf)

**预注册边界。** Git 的 10f8945e 同时引入了协议与探查结果，在可审历史中早于正式实验，无法单凭该提交证成签署早于探查。H1/H2 有指定量值或解析关系。H3 声称存在窄峰相位反转，协议未指定混合峰宽、具体格宽或相位分辨率；V1 设计中 s=.12、h=1、32 个间隔展示了存在例，不能把这一组参数视为在 V0 完整冻结。建议在说明中标明地点和时间可追溯至哪个版本。

**独立实测。** 在快照根运行：
```sh
python3 verify.py
python3 phasebin.py case --shape uniform --step .8660254037844386 --phase .3535533905932738 --out tie
python3 - <<'PY'
from math import sqrt
from model import analyze
worst=0
for n in range(1,81):
    h=2*sqrt(3)/n
    for d in (0,.01,.125,(1-sqrt(.5))/2,.25,.5,.785,.9375):
        obs=analyze("uniform",h,((n+1)/2+d)%1)[0]["raw_bias"]
        worst=max(worst,abs(obs-h*h*(d*(1-d)-1/12)))
print(worst)
PY
```
独立判据来自把支撑划为 n−1 个整格和两个比例为 d、1−d 的边格，加权计算 Var(Q) 的封闭式。640 个样例最大偏差 3.94×10⁻¹⁵。四整格时分界为 .3535533905932738 和 .6464466094067262，两处判为 tie，第一处 CSV 与 JSON 中未修正/已修正偏差约 ±.03125。验证器通过 594 行回放、54 格×5 矩。归档计数排除周期重复端点后为 427/149/0，35 项负方差。方法的总体条件、确定性、截尾及离散采样边界交代充分。可用上式将交点精度从离散夹逼推进到与解析基准比较，作为改进项。
