# P03 V3 · 最终独立复现评审

**通过。** 从冻结提交 `73e974402a71175cafbbeaed0cbe65ceed235de7` 的归档在空白临时目录重跑，复核产品入口、原反例和新增结果。运行环境为 Linux、CPython 3.12.14。使用绘图时为 Matplotlib 3.10.8，P04 使用 NumPy 2.3.5、SciPy 1.17.0 和单线程 OpenBLAS。复核未修改产品或 Git。复现虽覆盖原始数据和结论，其外推范围如下文。

## 命令

下列命令在包含仓库 /workspace/lab 的环境中执行。另附同目录 P03-replication-final-check.py；可将变量 review 换成它的所在目录。

```bash
set -eu
review=/workspace/scratch/reviews
tmp=$(mktemp -d)
git -C /workspace/lab archive 73e974402a71175cafbbeaed0cbe65ceed235de7 house-step--a83f6b--p03 | tar -xf - -C "$tmp"
cd "$tmp/house-step--a83f6b--p03"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$tmp/mpl" XDG_CACHE_HOME="$tmp/cache"
python -B -m unittest -v
python -B census.py census ../run
python -B verify.py ../run
python -B order_study.py census ../v3
python -B verify_orders.py ../v3
diff -qr evidence/v1 ../run
diff -qr evidence/v3 ../v3
PYTHONPATH=. python -B docs/reviews/P03-replication-check.py
python -B "$review/P03-replication-final-check.py"
```

## 复现结果和范围

11 项测试通过。V1 重新产生 99,708 个原始转移、2,968 个最简比例和四份首例，逐字节一致。未改动证据的核验退出 0。Hamilton 出现 2,990 次失席，Webster 为零。复跑原复核脚本所得六个平局优先次序 ABC、ACB、BAC、BCA、CAB、CBA 的失席次数分别为 2,990、2,990、2,778、2,967、2,761、2,967。每个优先次序都获得 1,649 个严格事件，首例都是 (1,3,5) 的 4→5。

**原评审缺陷已关闭。** 从同一正常输出做三份独立副本。分别将严格证书的 stages 改为 []、Webster_round_winners 改为五个 C、Webster_priorities_at_h 改为三个 bogus。对每份执行 verify.py 分别以状态 1 拒绝，末行依次为 “strict: incorrect stages”、“strict: incorrect Webster_round_winners”、“strict: incorrect Webster_priorities_at_h”。三项单独篡改在初版 df2dae11 均曾以 0 退出。

V3 新压缩原表、汇总和案例均逐字节再现；独立审核器确认 598,248 个规则选择结局和四个最小案例。再从每一行六个失席标记独立计数，0、1、2、3、4、5、6 个次序失席的样本数依次为 95,811、110、528、1,089、0、0、2,170。按平局规则变化的转移合计 1,727。

结论只适用于固定群体身份、指定权重格点、相邻席次数及固定平局次序，未估计实际选举频率。
