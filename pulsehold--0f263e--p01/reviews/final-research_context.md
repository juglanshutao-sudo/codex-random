# 独立研究终验 A · 接驳等候窗

评审人 `/root/research_context`。研究冻结版本 `4c0c6467b4ec9f224993cef62df28582e9a6044a`（`4c0c6467`），2026-12-03。在独立目录取该提交的文件运行。

**通过。** README 主结果旁已说明点 ETA 原对照只取一个全局偏移，分布控制器按信号质量拟合。V2 在这同一批已看过的留出日补做四种信息组合的比较，分层分布相对合并分布的均值差为 −0.016，95% 区间 [−0.508,+0.477]。试验支持本组合成客流的分布控制收益，对额外分层收益保留不确定性。重跑 [V1 独立探针](context-v1.md)，实际得到 steady +15、variable +45，分布减同信息点 ETA 的日配对结果 −5.11287 [−7.31702, −2.90873] 人分钟/接驳。

我又从逐日账本重组不同延迟的配对差，而后计算每日均值置信区间：

```sh
python -B - <<'PY'
import csv, statistics as s
D={}
for r in csv.DictReader(open('evidence/v3/paired-days.csv')):
    D.setdefault((r['panel'],int(r['shift_s']),int(r['day'])),{})[r['rule']]=float(r['total'])/int(r['pulses'])
for panel in ('aligned','jittered'):
    for t in ((15,16,39) if panel=='aligned' else (18,19,39)):
        z=[v['distribution']-v['adjusted'] for (p,k,d),v in D.items() if (p,k)==(panel,t)]
        m=s.mean(z); h=2.039513446*s.stdev(z)/32**0.5
        print(panel,t, [round(v,4) for v in (m,m-h,m+h)])
PY
```

原网格 +15、+16 秒的两点分别为 −2.2959 [−4.2567, −0.3350]、+0.1163 [−2.5207, +2.7533]。扰动后 +18、+19 秒为 −0.2046、+0.0491，两个区间均跨零。原阶段对照、训练样本及乘客负荷保持一致。V3 如实称 +16/+19 为此次样本均值变号，以逐点描述性区间标示；没有从扫描结果宣称运营阈值。

文献中的实时跟踪调度、下游相互影响及通过拥挤信息协调线路，和此处单支线、下一班固定、无容量约束的合成系统已有清楚区分。真实线路反馈、容量和独立运营日仍是外部验证范围。[Dessouky 等，1999](https://doi.org/10.1016/S0968-090X(99)00019-4) · [Dessouky 等，2003](https://doi.org/10.1016/S0965-8564(02)00010-1) · [Gavriilidou、Cats](https://repository.tudelft.nl/record/uuid:d5a4b133-4a9d-499f-9435-a9816f09eed8)
