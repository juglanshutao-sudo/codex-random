# 静态词典与真实拼写样本 · V3 独立终验

独立复现评审人 `/root/repro_review`，批次 `20261202-f706594b80d9`。以下命令在冻结 V3 的临时副本中执行。环境为 Linux x86_64，CPython 3.12.14，数值与绘图工具分别为 NumPy 2.3.5、SciPy 1.17.0 和 Matplotlib 3.10.8。

```sh
dir=lexicon-right-languages--f706594b80d9--p04
mkdir -p "/tmp/f706-repro-final/$dir"
git archive "83fd7230ddd92b5ac7470ef77487344db61853bf:$dir" | tar -xf - -C "/tmp/f706-repro-final/$dir"
cd "/tmp/f706-repro-final/$dir"
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/f706-review-mpl XDG_CACHE_HOME=/tmp/f706-review-cache
```

## 初审干预剂量与边界

25% 档在种子 11/29/47 下每个槽位都选 24 个词干，并集依次为 80/85/75 个，真正变化 71/76/68 个。新 README 明确了每个槽位独立抽取，逐行数据列出了这三项数量。复跑单族时，百分之百选中仍有零个词干变化，两端产物相同。重绘合成图得到与冻结 PNG 相同的 Git blob `aa7dfc088016a251fc36c31803d41ac8150d4199`。

## 真实语料与独立重开

```sh
python3 lexicon.py demo
python3 study.py --csv replay.csv
cmp replay.csv evidence/conditions.csv
python3 real_study.py replay-real
cmp replay-real/files.csv evidence/cmudict/files.csv
python3 plot_results.py
python -B -m unittest -q
```

对本地保留的上游原始词典重算 SHA-256 得 `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`。从该文件重做筛选与抽样，8192 词样本逐字节相同，摘要为 `d03172f6c4331f7fb59537bb0f32319a966006a60670e5a99230081cbcfa0d50`。在另一个进程重开样本 DFA，校验全部 8192 个词和 8809 个可达状态。示例三真三假全部符合输入词表。

合成 30 行和真实样本及对照的 files.csv（四语料、八索引、查询散列）逐字节一致。真实 trie/DFA 为 401071/143930 字节。三个对照的 DFA 为 217043、217872、217127 字节，节省率 54.5356%、54.3528%、54.5123%，均低于真实样本的 64.1136%。每个语料的 16384 次查询均得到 8192 次命中。13 项单测通过。

此次五次运行中位数（构建写入/重开/查询，毫秒）分别为 trie 133.37/75.47/30.17、DFA 105.89/15.95/22.22。与原文时间不同，字节及查询结果精确匹配，原文已标记墙钟时间依赖环境。**接受**。剂量问题已关闭，固定上游可重建，真实语料和对照结果已复现。

```sh
python3 sample_cmudict.py /tmp/20261202-f706594b80d9-P04/cmudict.dict > upstream-sample.txt
cmp data/cmudict-8192.txt upstream-sample.txt
sha256sum upstream-sample.txt /tmp/20261202-f706594b80d9-P04/cmudict.dict
python3 single_family.py > one-family.csv && cmp one-family.csv evidence/single-family.csv
python3 lexicon.py build upstream-sample.txt index
python3 lexicon.py query index/dfa.lxr examples/cmudict-queries.txt
python3 lexicon.py audit index/dfa.lxr upstream-sample.txt --minimal
python3 - <<'PY'
import csv
for r in csv.DictReader(open('replay.csv')):
    if r['density']=='dense' and r['shuffled_pct']=='25': print(r['seed'],r['selected_per_slot'],r['touched_stems'],r['changed_stems'])
PY
```
