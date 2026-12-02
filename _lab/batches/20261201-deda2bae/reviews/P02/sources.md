# P02 问题、文献与边界独立审查

评审任务 `/root/science_sources`（独立评审甲），2026-12-01 UTC。未参与本批产品编写或修改。核对说明书 §9.3 的问题与已有工作责任、项目登记与 README、实现、原始表和相应版本 diff。提交 `2fc75bfb49c00a89fead1aeba49bdf60d377abff`，项目树 `7147318c79fe90299df482ad1d49f46c99694f3f`，阶段 V1。环境 Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**判断：在预注册的语料及均匀轨迹内通过。** H1 表中为 31,383/164,881 字节，降幅 80.97%；H2 为 1440.25195/446.34229，约 3.23 倍；H3 的额外 512 字节等于 256 个独立单字节词各增 2 字节记录头。逐行研究表包含完整文件、逻辑字节、探查与块内还原。二分目录的读取、解码以及打开文件的全量成本边界已说明。256 个任意字节是二进制格式层的反例，不能用逐行 UTF-8 CLI 直接输入这份语料。

**资料核对。** LevelDB 已实现按间隔保存完整键、二分重启表后顺序恢复，而且其 Seek 可复用当前迭代位置。Stanford 教材 §5.2 讨论共享块指针及块内线性搜索，论文 §6.1 的 PFC 已有分桶差分与检索。同一目录密度下的字段成本分解与可重放语料是本项目的实验贡献。第 4 条文献应以第一作者 Miguel A. Martínez-Prieto 等署名。[LevelDB 构建器](https://raw.githubusercontent.com/google/leveldb/main/table/block_builder.cc) · [LevelDB 读取器](https://raw.githubusercontent.com/google/leveldb/main/table/block.cc) · [Stanford 教材](https://nlp.stanford.edu/IR-book/pdf/05comp.pdf) · [原论文](https://doi.org/10.1016/j.is.2015.08.008)

**可执行意见与反例。** “还原字节”在相同 k 下对完整词与差分词的 8/8 个对照完全相同。它累计被比较键的完整长度，是查询路径的代理量，无法单独度量因前缀编码带来的额外指令、复制或延迟。保持 4096 个键、2048 命中和 2048 近邻落空，把选词支持集改为每 64 个键的组首。下面结果中 k 越大，每查平均完整键长越小，方向与均匀轨迹相反。建议作为后验工作负载敏感性分析保留，并把 H2 的查询分布写进结论。

## 独立核对命令

在快照目录执行下列命令。研究证据来自本版本内的原始表。

```sh
cd /workspace/intake-deda/snapshots/P02/2fc75bfb49c0/lexicon-restarts--deda--p02
python -B - <<'PY'
import csv
from statistics import mean
from random import Random
from lexicon import build,Lexicon
R=list(csv.DictReader(open('evidence/study.csv')))
pairs={(r['corpus'],r['k']):r for r in R if r['mode']=='plain'}
F=[r for r in R if r['mode']=='front']
print('paired restored_means equal',sum(r['restored_mean']==pairs[r['corpus'],r['k']]['restored_mean'] for r in F))
keys=[f'archive/telescope/sector-{i//64:02}/frame-{i:04}'.encode() for i in range(4096)]
rng=Random(3119)
Q=[rng.choice(keys[::64])+(b'\x00' if j%2 else b'') for j in range(4096)]
for k in [4,16,64]:
    f=Lexicon(build(keys,k,True))
    costs=[f.lookup(q)[1] for q in Q]
    print(k,mean(c.restored_bytes for c in costs),mean(c.encoded_bytes for c in costs),mean(c.sequential for c in costs))
PY
```

实际输出如下。

```text
paired restored_means equal 8
4 308.25830078125 352.65478515625 0.5
16 269.49755859375 305.73388671875 0.5
64 230.73681640625 258.81298828125 0.5
```
