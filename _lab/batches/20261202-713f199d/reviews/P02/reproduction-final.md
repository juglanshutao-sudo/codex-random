# P02 一个坏测点 · 独立最终复验

独立复验人 /root/creative，2026-12-03。冻结提交 `2c25922eb260121f5c63bf366cc531eaaaa9eaad`。将项目文件逐一按 Git blob SHA 校验后复制到隔离目录，在 Linux、CPython 3.12.14 下运行。命令均从项目副本执行。

## 初审反例

```sh
printf 'value\n0\n1\n2\n3\n' > full.csv
python3 -B laglab.py inspect full.csv --start 0 --width 4 --shift 1e17 --lag 3
python3 -B laglab.py inspect full.csv --start 0 --width 4 --shift 1e17 --lag 3 --pairs-at 1
printf 'value\n0\n10000000000000000\n' > lost.csv
python3 -B laglab.py inspect lost.csv --start 0 --width 1 --shift .25 --lag 1
```

整段平移 10¹⁷ 后，三个滞后的 Matheron 估计为 0.5、2.0、4.5，CH 为 0.7978723404255319、2.7962250961202386、4.518072289156625，与各自的清洁值相等。三个条件均有 boundary_pairs=changed_pairs=0，点对明细只含表头。第二个输入在浮点差分上吸收 0.25；该行恰当地报告 boundary_pairs=1、changed_pairs=0。全段平移不变量及点对计数均符合独立手算。

## 主流程与出图

```sh
python3 -B pilot.py
python3 -B laglab.py experiment --seed 71302 --reps 200 --bootstrap 999 --out results
python3 -B -m unittest -v
python3 -B figure.py results
python3 -B laglab.py inspect evidence/run/example.csv --start 126 --width 5 --shift 15 --lag 12 --pairs-at 2
diff -r results evidence/run
```

200 剖面、内部 +15 条件降幅 0.884746，95% 配对区间 [0.871604,0.896731]。7 项测试通过，所有数值表与两幅 PNG 均逐字节复现。实开 curves.png 和 targets.png，各缩至 1050 像素宽。三种位置的红、绿和虚线可辨。另一幅两面板共用纵轴，对三种位置从“偏移当误差”换到“偏移当信号”，柱高优劣均反转。新增图 SHA-256 为 `b149e6fd7f9ac30fcb544dc389abcedcdb4b4b728a18d0ad1515fd8b79bc38de`。本轮初审问题已闭环。
