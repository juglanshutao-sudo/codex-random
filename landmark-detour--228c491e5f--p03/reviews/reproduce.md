# P03 复现与反例评审

评审人：独立复现实验员 B，2026-12-01。对象为 V1 冻结提交 `75eb7217f83e69b0000564e9fb673804d0bdc9c3` 下的 `landmark-detour--228c491e5f--p03/`。环境为 Linux、CPython 3.12.14。

**裁决。** 三张冻结屏障图均满足至少减少 20% 中位展开数的假设。即便四个角点均可达且起点估价恰好等于真距，四地标 ALT 也可能比曼哈顿访问更多节点。

## 实际重跑与独立核算

```sh
cd /workspace/review-b/landmark-detour--228c491e5f--p03
export PYTHONDONTWRITEBYTECODE=1
python3 detour.py study --out /tmp/repro-b-75eb7217-p03
diff -rq evidence/main /tmp/repro-b-75eb7217-p03
python3 detour.py route examples/wall.txt --start 2,0 --goal 6,0 --budget 4 > /tmp/repro-b-75eb7217-p03-wall.json
cmp evidence/example-route.json /tmp/repro-b-75eb7217-p03-wall.json
```

九张地图、两张 CSV、裁决 JSON 和样例比对均返回 0。我对地图文本独立实现坐标队列 BFS，由行列边界和墙字符直接求邻居，计算九图 450 对端点的距离或不可达状态。全部 2,250 条方法记录的距离吻合。逐查询表没有每条路径的节点序列，正式运行的逐边有效性由产品自身检查，样例与额外反例可用 route 输出节点序列。

将 `queries.csv` 的展开数按地图、算法分组，取 1−median(ALT4)/median(Manhattan)。按尺寸从小到大得到 0.8021978022、0.8063891578、0.8139130435。对应的每查询平均边扫描节约为 742.80、1477.10、2554.54；三个开阔、三个封墙对照的节约均为 0。

## 可重放的四地标性能反例

我以随机种子 1710 搜索 9×9 无向小图，筛选两者距离一致且 ALT4 至少展开两倍节点的一例。可直接重放该地图。

```sh
cat > /tmp/repro-b-75eb7217-p03-map.txt <<'EOF'
....#....
.......#.
....#.#..
##.#...##
...#.....
.........
....##...
...#..#.#
....#..#.
EOF
python3 -B detour.py route /tmp/repro-b-75eb7217-p03-map.txt --start 3,2 --goal 2,8 --budget 4
```

曼哈顿和 ALT4 的起点下界及最终距离均为 7，返回同一条有效路径。曼哈顿展开 7 次、扫描 22 条边，ALT4 展开 14 次、扫描 45 条边；四地标预处理另扫描 498 条边。三张正式图的结果可重现，这张图说明起点下界相同并不保证中途搜索排序或展开数量相同。建议增加此类对照并分列预处理成本、边扫描及堆操作。该图经过有目的的筛选，仅用于存在性反例，不能从中估计一般地图上的失利比例。

第一张反例图的右下角地标孤立。我进一步限定所有通行格属于同一连通分量、四个角均为空地，又找到以下例子。

```sh
cat > /tmp/repro-b-75eb7217-p03-connected.txt <<'EOF'
.......#.
.....#...
.....#...
.........
#...#.#.#
.#...##..
.#.....#.
.##......
.....###.
EOF
python3 -B detour.py route /tmp/repro-b-75eb7217-p03-connected.txt --start 6,1 --goal 2,5 --budget 4
```

BFS 可从左上角抵达全部 64 个通行格。两者起点下界与真距均为 8，曼哈顿展开 8 次、扫描 27 条边，ALT4 展开 16 次、扫描 51 条边，另付 720 次预处理扫描。排除地标孤立后仍出现展开量翻倍。
