# 独立评审一 · 研究问题与参照

审阅版本为 `20a75a79`，P03 与首次冻结的 `7e840ea8` 内容相同。环境为 Linux x86_64、CPython 3.12.14，以下命令在项目目录中运行。等间隔抵消与 A 专属偏时的线性残差可复现。二次延迟下的排程选择仍需定量解释。

## 核验文献

Doiron、Beers 手册第 54–55 页明确采用等间隔，式 4.8–4.10 比较 ABAB 和 ABBA，随后指出测量用时拉长可能削弱线性假设。Nguyen 的 16 个位置实例及式 (4) 对应二元等幂和判据。Bolker 等的分杯实例使用 ABBA 和 ABBABAAB，其含义依赖分杯位置。当前模型是同一多项式叠加到两件读数，实际量块校准还涉及参照标准及重复性，文件对应用范围的限定恰当。[NIST 手册，第 54–55 页](https://emtoolbox.nist.gov/Publications/NISTMonograph180.pdf#page=54) · [Nguyen，式 (4)](https://users.rowan.edu/~nguyen/papers/new-proof-prouhet-tarry-escott.pdf) · [Bolker 等，第 1–2 页](https://arxiv.org/pdf/1304.6756)

## 复核

`python3 -B -m unittest` 通过 5 项。`python3 -B experiments/sweep.py | cmp - evidence/v1/sweep.csv` 退出 0。追加以下同一时距、同一系数、同一 A 偏时的跨块阶比较。

```sh
python3 -B - <<'PYRUN'
from weigh import analyze
for m in range(3, 7):
    for d in ('0', '1/4'):
        r = analyze(dict(m=m, scheme='ptm', a_delay=d, coefficients=[0, 0, 1]))
        print(m, d, r['observed_bias'], r['first_nonzero'])
PYRUN
```

等间隔四例的偏差均为 0，首个非零阶依次为 3、4、5、6。偏时后四例首个非零阶皆为 1，二次项造成的读数偏差依次为 29/16、61/16、125/16、253/16。注意首个非零矩与给定多项式对读数产生的偏差是两个量。

## 要求作者处理

- **优先级高**。关于“下一组该如何排”，V1 提供理想情形的块阶选择以及纯线性的 cδ。上述反例表明，在每步物理间隔固定、块阶增加的条件下，四次加长测量使二次残差显著增大。应在指南和可执行校核中给出 m≥3 时 D₂=δ(2^m−1)+δ²。推导用等距 D₂=0 以及 A 的平均标称时刻 (2^m−1)/2。若加入一次与二次系数，残差即 c₁δ+c₂D₂。给定容许偏差时，可据此核对特定方案。验收时将解析式逐块阶和读数重放对照，至少含一个负系数或非 1/4 的 δ。
- **优先级中**。表述上述增长时需指定“固定采样间隔”。若所有时刻缩放至相同的总测量时长，系数和物理偏时须采用相同单位后重算。现有 150 格中的二次行已可用于复现，不能将增长归因为排程顺序本身。
