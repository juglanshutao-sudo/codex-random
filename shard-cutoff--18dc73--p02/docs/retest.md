# 分片 Top-K 最终独立复验

**通过。** 在 Linux、Python 3.12.14 以独立临时目录重放了歧义 CSV、冻结实验和补充建档实验。复验人 `/root/verify_research_final`。审查对象与处理意见见[来源](review-sources.md)、[方法](review-method.md)、[复现](review-repro.md)。

| 版本 | 项目源码提交 | shardcut.py SHA-256 |
|---|---|---|
| V1 | `676881889a539ebb33ab3e8695adba4f4babeff0` | `12d57be7197e2346cb4604d411744eef3fa43de3cc0b74fb66a4d8ef912e6621` |
| 复验版本 | `95ca695a52e12ce3e3ccb2b90ddd54b4ad8abf51` | `a48a922a951a45c03baef0cf6cbe57de156ecbb0e6ef7e368ef517367a37e7dc` |

两版 `study.py` 的 SHA-256 都为 `37e7e8ec183af8e92ddb35d960949b93675489889c2169caa35459294fee0066`。当前 `supplement.py` 为 `3bc973f5cc9a9616c6dfb3d777bddd69dfcacf26b9ae7c9dd0d9462782384994`。以下命令从项目目录运行，两个版本均从普通 CLI 进入。

```sh
d=$(mktemp -d)
p=$(basename "$PWD")
git show "6768818:$p/shardcut.py" > "$d/shardcut.py"
printf '%s\n' 'shard,score,id,score' 'east,99,1,0' 'west,1,2,98' > "$d/ambig.csv"
python -B "$d/shardcut.py" pack "$d/ambig.csv" "$d/v1.bin"
python -B "$d/shardcut.py" query "$d/v1.bin" --k 1
python -B shardcut.py pack "$d/ambig.csv" "$d/current.bin"
test ! -e "$d/current.bin"
python -B -m unittest -v
python -B probe.py
python -B study.py "$d/main"
for f in raw.csv summary.csv hypotheses.json; do cmp "$d/main/$f" "evidence/$f"; done
python -B supplement.py "$d/new"
diff -rq "$d/new" evidence/supplement
sha256sum -c evidence/v3.sha256
```

**导入与停止边界。** V1 成功打包并给出 `[[98,2]]`；当前打包退出 2，输出 `shardcut: duplicate CSV column`，目标不存在。3 项测试通过，其中包括三种重复字段、两种行宽错及 324 种方法／数据边界组合。V0 同分探针复得首候选 (60,9)、全局赢家 (60,2)。示例以页长 2 打包后，`query --k 3 --method bound --trace` 返回 (99,2)、(99,14)、(97,8)，载荷 3 页、6 行、96 字节，严格截止凭据 97 > 86，仍有两个分片未读尽。

**冻结结果。** 432 条原始记录与独立按源行完整排序的对照吻合，三份主结果逐字节相同。H1 为 0.9090909090909091，H2 全部耗尽、均比 16，H3 为 11.333333333333334。90.91% 只适用于分离分数、精确摘要、K=16 与预开所有片的普通归并比较。

**等信息基线与建档成本。** 标准输出为 `36 source archives, 576 exact query comparisons, 2304 deterministic reuse projections.`。四份补充 CSV 逐字节一致，V3 清单 10 项全为 OK。在重建的 CSV 上独立检查了 36 行建档守恒、576 个首次严格节省次数 `C//(S-A)+1`（仅在 A<S 时成立）和 2,304 个 `C+N*A` 投影。K=16 平均读页数如下。

| 分布 | 量化步长 | 普通归并 | 上界 | 混合归并 |
|---|---:|---:|---:|---:|
| 分离 | 1 | 33 | 3 | 2 |
| 分离 | 4096 | 33 | 34 | 33 |
| 交错 | 1 | 32 | 12.25 | 12.25 |
| 交错 | 4096 | 32 | 32 | 32 |
| 全同分 | 1 / 4096 | 32 | 512 | 32 |

每份预排序源检查 4,096 项与 4,064 对片内顺序，CSV 为 48,057–55,195 字节，目录 522–586 字节，额外写入 65,536 个载荷字节。结论适用于可信、不可变归档和全局唯一 ID。粗化发生在查询端，两种精度支付相同目录读取量。复用次数是逻辑流量模型推算，真实缓存、写读成本、上游排序和设备时延仍待单独测量。
