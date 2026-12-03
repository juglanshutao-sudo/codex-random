# V3 · 五地合查与逐候选半年

V2 修复了初审发现的重复字段、字母身份和未知图形问题。V3 在相同 Kodak 版次下新增法国 Vincennes、德国 Kopenick 的 1934–1939 各六行。跨表同码保留两个年份；对有厂方规则与确证测量的候选，进一步注明 1–6 或 7–12 月。开口时间、缺测、非表列间距和非适用产地都有对应的可检查状态。

从本项目目录运行：

```sh
sha256sum -c versions/v3/SHA256SUMS
mkdir -p /tmp/edge-year-v3
tar -xf versions/v3/source.tar.gz -C /tmp/edge-year-v3
cd /tmp/edge-year-v3
python -B -m unittest -v
python edge_year.py examples/border.json
python edge_year.py examples/hoogerhyde.json --json
```

实际输出见包内 evidence/v3-tests.txt、v3-practical-rerun.txt、v3-archivist-rerun.txt 及 border-report.json。后两组探针由两位初审者分别编写，V3 重跑由项目作者执行。检查不能替代对馆藏原件的鉴定。
