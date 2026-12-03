# 词尾右语言 · V1 独立复现

独立评审任务为复现与反例，评审人 `/root/repro_review`。批次 `20261202-f706594b80d9`，V1 冻结提交 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。在运行前将四个课题的 84 个受版本控制文件逐一按 Git blob 算法计算 SHA-1，与 `git ls-tree -r` 的记录核对，并在 `/tmp` 中运行核对过的副本。以下命令均在本课题的独立副本目录执行。Linux，CPython 3.12.14。 使用 Python 标准库。

## 文件大小与配对核对

```sh
python3 lexicon.py demo
python3 study.py --csv replay.csv
cmp replay.csv evidence/conditions.csv
sha256sum replay.csv
```
样例磁盘长度 595/321 字节，两个索引均通过 22 个词的集合核对。30 行文件的 SHA-256 为 `600eeec6b6f49c30c652a5f9af837c69e683c699a394ab57d2522d514f37e3ba`。密集组 0/100 两端 trie=21979，DFA=1066/4322 字节；分散组 trie=24523，DFA=1498/6866 字节。另做只有一个词族的边界对照，0 与 100 的词表和 DFA 文件逐字节相同。两组皆为 48 词，trie=1975、DFA=188 字节。这限定了结论对族标多样性的依赖。

```sh
python - <<'PY'
from study import corpus
from pathlib import Path
for frac in (0,100):
    w,b=corpus(stems=16,slots=3,families=1,seed=987,shuffle=frac)
    Path(f'family-{frac}.txt').write_bytes(b'\n'.join(w)+b'\n')
    print(frac,b)
PY
python3 lexicon.py build family-0.txt family0 && python3 lexicon.py build family-100.txt family100 && cmp family-0.txt family-100.txt && cmp family0/dfa.lxr family100/dfa.lxr && python3 lexicon.py audit family100/dfa.lxr family-100.txt --minimal
sha256sum replay.csv
python3 - <<'PY'
import csv
for r in csv.DictReader(open('replay.csv')):
    if r['seed']=='11' and r['shuffled_pct'] in ('0','100'):
        print(*(r[k] for k in ('density','shuffled_pct','trie_bytes','dfa_bytes','bytes_saved_pct')))
PY
```

## 中间档的干预单位

实验每个槽各自选择一批词干。README 将横轴称为“被抽中的词干比例”，易被理解为全局只有该比例的词干接触干预。重建随机抽样顺序并逐词比较，25% 档每槽选中 24/96 个，跨槽并集及实际改变情况如下。

| 种子 | 至少入选一槽 | 有词缀实际变化 | 相异词缀集合数 |
|---:|---:|---:|---:|
| 11 | 80/96 | 71/96 | 79 |
| 29 | 85/96 | 76/96 | 84 |
| 47 | 75/96 | 68/96 | 75 |

建议 P04 作者将 README 与图横轴标成“每个槽位独立抽取的词干百分比”，允许用户把表中实际改变数与剂量分开解释。端点的六组配对结论复现。状态为 V1 待修正文案与复验。

```sh
python - <<'PY'
from study import corpus
from collections import defaultdict
import random
for seed in (11,29,47):
    for frac in (25,50):
        w,_=corpus(seed=seed); z,b=corpus(seed=seed,shuffle=frac)
        changed=len({a[:4] for a,c in zip(w,z) if a!=c})
        rng=random.Random(seed); lab=list(range(96));rng.shuffle(lab); chosen=set()
        for i in range(6):
            o=list(range(96));rng.shuffle(o);chosen.update(o[:96*frac//100]);rng.shuffle(lab)
        print(seed, frac, len(chosen),changed,b)
PY
```
