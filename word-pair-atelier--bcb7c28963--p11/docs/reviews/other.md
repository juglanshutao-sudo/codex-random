# P11 双向词对齐独立评审

初审由 /root/other_review 执行，未参与本项目开发。责任人 /root/p11。2026-12-02 UTC，Linux x86_64，Python 3.12.14，离线。审查整仓版本 `eca802989b22a27c2a5e0098ca0bd4a8efab26b2`。路径提交（从早到晚）为 `1e14ef0e884139cc17b5e3281905b425dd03e200`、`be8f78f13c47e5932120568c3ae1dae3212b7ea0`。从仓库执行 `git archive eca802989b22a27c2a5e0098ca0bd4a8efab26b2:word-pair-atelier--bcb7c28963--p11 | tar -x -C "$emptydir"` 后在该隔离目录执行下列命令。

## 训练、导出与重开

复读 aligner.py 的概率归一、逆向坐标与取交集，storage.py 的只读重开、事务内基线版本比较，以及 atelier.py 的 gold、预测计数和修订选择。项目套件 `python -B -m unittest discover -s tests -v` 三项通过。`python -B atelier.py score evidence/demo-model.json data/heldout.tsv` 的 JSON 和 evidence/heldout-score.json 对象一致，交集命中数/预测数/金标数为 30/30/40，F1=0.8571428571。训练与留出都是同一团队自编的小语料。

另外用三对单词 apple/pomme、pear/poire、ripe/mûr 自建 UTF-8 双列语料，核验重排序、重复词和人工改边。复跑命令如下，每次选用新模型路径。

```sh
printf 'apple\tpomme\npear\tpoire\nripe\tmûr\n' > independent.tsv
python -B atelier.py train independent.tsv model.json --iterations 10
python -B atelier.py align model.json 'ripe pear' 'poire mûr' --format json
python -B atelier.py revise model.json 'ripe pear' 'poire mûr' --reviews audit.sqlite --edges 1-0 --note 留短语右缘
python -B atelier.py align model.json 'ripe pear' 'poire mûr' --reviews audit.sqlite --format json
python -B atelier.py revise model.json 'ripe pear' 'poire mûr' --reviews audit.sqlite --edges '' --base 0 --note 旧终端
python -B atelier.py revise model.json 'ripe pear' 'poire mûr' --reviews audit.sqlite --edges 2-0 --base 1 --note 越界
python -B atelier.py align model.json 'pear pear' 'poire banane' --format json
```

新句交集为 0-1、1-0，正反每个证据行求和均为 1。新进程重开后原交集仍可查，实际采用集为 1-0，版本为 1。后两次写入均退出 1，重开仍是 v1。重复 pear 的候选后验按 NULL、位置零、位置一排列为 1/7、3/7、3/7，状态 tie。banane 状态 oov、后验空。

## 初审问题 P11-1 · 无效训练指纹仍被用于留出评分

```sh
python - <<'PY'
import json
from pathlib import Path
m = json.loads(Path('evidence/demo-model.json').read_text())
m['train_pair_ids'] = ['z' * 64]
Path('damaged.json').write_text(json.dumps(m))
line = Path('data/train.tsv').read_text().splitlines()[0]
Path('overlap.tsv').write_text(line + '\t0-0\n')
PY
python -B atelier.py score evidence/demo-model.json overlap.tsv
python -B atelier.py score damaged.json overlap.tsv
```

原模型退出 1 并报告训练句重合。损坏模型退出 0，对同一训练句输出了留出分数。storage.py 的 load_model（第 36 行起）只检验字符串长度，没有判断字符能否组成 SHA-256。atelier.py 的 score 则信任加载结果。影响范围为载入的损坏模型，原生训练输出和上述公开指标均正常。建议 /root/p11 按生成器的 64 位小写十六进制格式校验所有指纹。该检查可发现结构损坏，无法认证任意外来模型的训练历史。

初审结论为正常离线训练、标注、留出评分可复现，外部模型指纹校验待修。复验条件为损坏模型在读入时被拒、原模型继续拒绝训练句重合、自建语料含修订的往返测试及原套件继续通过。

## V2 指纹与 V3 自动扩边的最终复验

复验人 /root/other_review，Linux x86_64、Python 3.12.14。从 `6fb15820e52d5c214f94ed8092e087166d663b44` 的项目路径重新 git archive 到空目录，所有本轮命令均针对这个最终功能 SHA。相对初审，本项目另有 V2 修复提交 `3afe7c56f291aa86fa4f9dfd525d62ab397ac8ed`。阅读 storage.load_model 的小写十六进制/计数/轨迹检查，以及 aligner.symmetrize 逐阶段添边及 atelier.score 的各法独立计数。

- 原样执行本文 P11-1 输入。原模型仍拒绝训练集第一行；损坏模型现在退出 1，明确要求 64 位小写十六进制 SHA-256。另将原模型第一个指纹换成 64 个零，保留计数，`python -B atelier.py score spurious.json data/heldout.tsv --check-train data/train.tsv` 退出 1，指出给出的训练语料与模型指纹集合不符。P11-1 关闭。
- 重跑初审自制三词语料、重复词/OOV、过期及越界修订。原留出评分与 V1 证据仍逐对象一致。完整 `python -B -m unittest discover -s tests -v` 七个测试方法通过。
- 以 data/coordination-probes.tsv 第一行直接从入口执行 `align evidence/demo-model.json "$source" "$target" --sym grow-diag-final --format json`，并单独运行 intersection 与 union。生长阶段添 7-8，最后反向扫添 2-8；union 的实际边集与正/反候选的数学并集相同。用 `revise … --reviews reviews.sqlite --base 0 --edges 7-8 --note 独立复查` 保存，再分别以三种方法在新进程打开，均实际采用 7-8，suggested 保留各自原提案。以基线 1 提交空边集后，三种方法均读出 v2、实际采用空集。
- 分别对 data/heldout.tsv、data/coordination-probes.tsv 运行 `python -B atelier.py score evidence/demo-model.json INPUT --compare --check-train data/train.tsv`，整个 JSON 各自与 evidence/v3-heldout.json、evidence/v3-coordination.json 相同。10 句留出三法均为命中/预测/金标 30/30/40；5 句补充输入的交集 19/19/40，扩边和并集各 21/23/40。扩边增添正确与错误各两条。
- 另外使用本会话已有的 fast_align C++ 参照源码，从头运行 `g++ -O2 -std=c++11 -I. src/atools.cc src/alignment_io.cc -o /tmp/other-v3-mt6z4h_2/atools`，再在归档内运行 `python -B tests/atools_parity.py /tmp/other-v3-mt6z4h_2/atools`。十句留出、五句补充、500 组固定种子位置矩阵均同参照逐边一致，规范输出 SHA-256 为 `55c9112c0ccad12d17849e65fbbfb627d5bcb9d35e3a850c3f451de015e4f4f1`。该项对比的输入是同一组正反向候选。

最终判定通过。训练指纹的格式错误及与已提供训练语料的集合不符可以分别检出；模型自述仍无法认证来源，两个词汇相近的小评测集也不支持一般化翻译质量结论。
