# 独立复现与反例审查

评审任务为 `/root/review_repro`，未参与实现。审查版本 `6768818`，使用该提交的示例和预注册种子 71–82。环境为 Linux、Python 3.12.14、标准库。在独立副本项目目录执行以下命令。

```sh
python -B shardcut.py pack examples/ranked.csv ../ranked.bin --page-size 2
for m in bound merge full; do
  python -B shardcut.py query ../ranked.bin --k 3 --method "$m" --trace > "../$m.json"
done
python -B study.py ../reproduced
for f in raw.csv summary.csv hypotheses.json; do cmp "../reproduced/$f" "evidence/$f"; done
```

三个 cmp 均退出 0。研究标准输出与示例查询的摘录如下。

```text
"mean_paired_saving": 0.9090909090909091
"all_exhaustive": true
"mean_paired_ratio": 16.0
"mean_paired_ratio": 11.333333333333334
"validated_runs": 432
```

示例上界法读 3 页、6 行、96 个载荷字节，返回 (99,2)、(99,14)、(97,8)。末尾证书为 97 > 86，剩 2 个分片仍含未读行。三份再生成文件 SHA-256 起始 12 位分别为 `e3485a302b94`、`9c3b73c76438`、`41b79236ac2d`。

独立对照使用仅含表头的 CSV 及五行含带符号 int64 两端、负得分和同分的交错分片（按源行顺序为 e/MAX/−2、w/MAX/MIN、e/−1/3、w/−2/4、e/MIN/MAX）。设置页长 1，组合 K=1、3、9，量化步长 1、9、2⁶⁴ 及三种方法。将每份 CLI JSON 与单独按得分降序、ID 升序排序的结果核对，同时按轨迹重计页与记录。

```text
54 CLI queries matched independent signed-score and tie-ID order; page/row counters matched traces
```

## 歧义 CSV 会得到表面确定的排名

将下列内容写入 `../ambig.csv`，运行 `python -B shardcut.py pack ../ambig.csv ../ambig.bin` 后执行 `python -B shardcut.py query ../ambig.bin --k 1`。

```csv
shard,score,id,score
east,99,1,0
west,1,2,98
```

实测打包与查询均退出 0。查询输出 `top=[[98,2]]`、`reason="strict_cutoff"`、`max_unread_upper=0`。第一列 score 给出的最高分为东片 99，第二列给出的最高分为西片 98。表头检查转为集合后丢失重复字段信息，CSV 解码静默选择后列。负责人 `/root/p02` 需在打包前拒绝重复的必需字段，并以该夹具验证退出 2 且未发布归档。状态为待复验。

三项研究假设在给定分布、页读取模型和可信归档条件下获得支持。该输入问题影响自备 CSV 导入。
