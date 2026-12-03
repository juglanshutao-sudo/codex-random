# P01 方法终审 · 通过

独立评审 /root/science_method 于 2026-12-03 UTC 用 `git archive fba26b2fb24bbf31e3d1df4b1e01cb8b3c11e5bf:fossil-last-bed--4e21931763--p01` 提取冻结子树。环境为 Linux x86_64、CPython 3.12.14；以下计算使用标准库。

V1 的两个公开入口反例均已修正。同一极小正努力尾段分别返回 41 m 和超窗，窗口顶为 101 m。复跑原独立脚本再次按 144,000 条原始最高点重算 24 个覆盖、超窗和分母组合，与归档一致。代码从 CSV 保留十进制精度，严格比较段端质量并令真正零密度的段返回完整水平集。[原意见](method.md) · [终版回归输出](method-final/regression.txt)

V3 从种子重建每次采集事件的中心、环绕后各标本的位置及两种上界，核对全部 192,000 个配对剖面的覆盖和超窗，按组核算条件覆盖。另将单位圆按所有弧端点分段，直接积分单事件命中概率，16 个理论覆盖与归档在 1e−14 内一致。单事件、小位移时，误计八件独立的理论覆盖为 0.31409398；固定留首件为 0.95，但 24,000 次中 22,161 次超窗，仅 617/1,839 个有限上界覆盖。八个独立事件时，两种方法逐次相同。首件法得到模拟中事前已知的事件 ID，此限定与文中结论相符。[独立种子与圆弧复算](method-final/clusters_check.py) · [输出](method-final/cluster-output.txt)

复核命令在冻结项目根运行，`R` 为仓库的 `_lab/batches/20261202-4e21931763/reviews/P01` 绝对路径。

```sh
python -B "$R/method/check.py" .
python -B verify.py
python -B clusters.py --out /tmp/p01-method-final-replay
cmp evidence/clusters.csv /tmp/p01-method-final-replay/clusters.csv
cmp evidence/cluster-outcomes.csv.gz /tmp/p01-method-final-replay/cluster-outcomes.csv.gz
python -B "$R/method-final/clusters_check.py" .
```

两份重新生成的聚类实验数据逐字节相同。结论限于所列的已知起点、检测努力和合成事件依赖结构。
