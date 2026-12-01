# P03 冻结 V3 资料与结论复验

独立评审甲 `/root/science_sources`，2026-12-01 UTC；未参与产品修改。冻结提交 `78e55c17e387478303d97ecc6b2e18792e587339`，项目树 `a1f9a50e1e2ba0a291eef3d0868ea1a301b1a161`。Linux x86_64、Python 3.12.14、SciPy 1.17.0、NumPy 2.3.5。前次审查及原登记指标独立计算程序见同目录 [V1 报告](sources.md)。

**结论：通过。** V1 对输入方式的保留已关闭。原始 195 行结构结果、1365 个旧时块给出的六单元指标与历史 112 次回本均可复算。V3 明确区分固定数值输入与上次输出作为下一次输入，并在每块结尾对照原坐标里的八次结果。论文 §3.1 的 IOS 调换输出输入，此实现每次分配输出数组；版本记录已经披露这一差别。[Asudeh 等，§3.1](https://arxiv.org/html/2506.10356v2)

逐块重建七轮、六组合，每轮位置无重复，所有配对节省、同号轮数及回本阈值与 V3 汇总逐项一致。RCM 两种负载均有 7/7 正收益，对应 187 及 171 次；度排序两种负载都是 4/7。全部 42 块最大相对终值误差约为 4.35e−16。单次准备、固定矩阵、单机器及八步短链不能推出整套求解器的耗时，也不能从两条中位数推断不同硬件上谁先回本。

## 复验命令与输出

下列命令可在冻结目录重放。比较文件放在评审临时目录。

```sh
cd /workspace/intake-deda/snapshots/P03/78e55c17e387/mesh-order-budget--deda--p03
mkdir -p /tmp/deda-review-science
python -B - <<'PY'
import csv,math,statistics
R=list(csv.DictReader(open('evidence/workload/blocks.csv')))
S=list(csv.DictReader(open('evidence/workload/summary.csv')))
assert len(R)==42
for j in range(7):
    assert sorted(int(r['position']) for r in R if int(r['block'])==j)==list(range(6))
for s in S:
    w,m=s['workload'],s['method']
    def col(method):return {int(r['block']):int(r['elapsed_ns'])/int(r['steps']) for r in R if (r['workload'],r['method'])==(w,method)}
    base,x=col('input'),col(m)
    d=[base[j]-x[j] for j in range(7)]
    median=statistics.median(d); pos=sum(n>0 for n in d)
    be=str(math.ceil(int(s['setup_ns'])/median)) if pos==7 else ''
    assert (median,pos,be)==(float(s['paired_saving_ns']),int(s['positive_blocks']),s['break_even_calls'])
    print(w,m,pos,median,be or '-')
print('max relative error',max(float(r['relative_max_error']) for r in R))
PY
python -B test_report.py
```

实际退出码为 0。原始输出如下。

```text
fixed input 0 0.0 -
fixed degree 4 43598.5 -
fixed rcm 7 863580.375 187
chain input 0 0.0 -
chain degree 4 158198.625 -
chain rcm 7 947249.625 171
max relative error 4.3482860841151153e-16
test_frozen_run (__main__.ReportContract.test_frozen_run) ... ok
test_refuse_mutations (__main__.ReportContract.test_refuse_mutations) ... ok

----------------------------------------------------------------------
Ran 2 tests in 2.127s

OK
```
