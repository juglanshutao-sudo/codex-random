# P16 独立系统评审 · 同度异构图、预算与 W3C 样本

评审人 /root/p13，2026-12-03。验证提交 e613d380c082acbce3e4d12a7baddf4a67ae39a3，项目子树 efe0fa817b2ada682e0dadb0feb6e005d5c1bd95。通过只读打开松散对象并校验 SHA-1，把这棵树提取到独立临时目录。本人未参加 P16 源码实现；曾在立项时提出该候选。环境 CPython 3.12.14，未装 RDFLib。自带七项 unittest 均通过，额外输入与检查在下文给出。

## 自建同度异构反例

我构造各有六个节点、18 条有向三元组的两图。两图均连通，每点入度、出度均为三，谓词固定为 urn:edge。三棱柱有两个三角形，完全二部图 K₃,₃ 没有三角形。独立枚举全部 720 个置换，满足边集合相等的置换数为 0。下列脚本可直接生成输入和真值。

```python
from itertools import permutations
from pathlib import Path

prism = [(0,1), (1,2), (2,0), (3,4), (4,5), (5,3), (0,3), (1,4), (2,5)]
k33 = [(a,b) for a in range(3) for b in range(3,6)]
def directed(edges):
    return set(edges) | {(b,a) for a,b in edges}
p, k = directed(prism), directed(k33)
assert sum({(m[a], m[b]) for a,b in p} == k for m in permutations(range(6))) == 0
for name, edges, ids in [('prism',p,'abcdef'), ('k33',k,'abcdef'), ('prism-r',p,'qstyux')]:
    lines = [f'_:{ids[a]} <urn:edge> _:{ids[b]} .\n' for a,b in edges]
    Path(name+'.nt').write_text(''.join(sorted(lines, reverse=(name=='prism-r'))))
```

| 实际 CLI 操作 | 返回码与原始关键信息 |
| --- | --- |
| compare prism.nt k33.nt --budget 1000 | 1，different；左 19 分区、12 叶，右 127 分区、72 叶 |
| compare prism.nt prism-r.nt --budget 1000 | 0，equivalent；六个见证映射分别为 a→q、b→s、c→t、d→y、e→u、f→x |
| compare prism.nt k33.nt --budget 126 | 3，undecided；右侧已经找到 71 个叶子，省略 canonical 和 mapping |
| compare prism.nt k33.nt --budget 127 | 1，different |
| canon k33.nt --budget 126 --format nt -o canonical.nt | 3，已存在文件的 ORIGINAL 原样保留 |
| canon k33.nt --budget 127 --format nt -o canonical.nt | 0，文件 SHA-256 为 db4ca82fbc85bddce004b98fbddac019ed3949150f287e45338d317ec6f8bf97；重开并和 k33.nt 比较返回 0 |

各命令的前缀为 `python -B nameless.py`。我另外用纯 Python 集合读取原三元组，按 left_to_right 的见证替换主、宾语标签，所得 18 条边与重命名后输入逐项相同。

## W3C 已批准数据的独立交叉核对

从上游资料的独立副本读取固定提交 5ffaaa13c0e19a2a2f9e60d0ecd9efaf3edab633 的 manifest.csv、test020-in.nq 和 test020-rdfc10.nq。清单将集合 020 的 diamond 定为 Approved。两份文件 SHA-256 依次为 fdc56ad22cbe5f590da7b7bd537d57b3bbc072f0aebb35c04a9d620344062cfb 和 c8136cd87e6ef2a278f2f3e017f5aabff154ab5d6a4793b4564bafb1728e71fb，与仓内样本逐字节一致。直接以这两个上游文件运行 compare 且预算为 1，得到 equivalent，见证 e0→c14n2、e1→c14n0、e2→c14n1。独立转换全部四条边，恰得右图。右规范行回溯来源顺序为 1、2、4、3。这里确认已知等价输入及出处，仅对默认图子集和项目自己的证书格式作判断。[W3C 原始数据](https://github.com/w3c/rdf-canon/tree/5ffaaa13c0e19a2a2f9e60d0ecd9efaf3edab633/tests/rdfc10)

## V1 判断与深化方向

在上述语义、精确预算边界、见证回放及重开导出测试中未发现错误。成熟图同构实现常利用已经证实的自同构剪枝；当前实现会枚举高度对称的候选。K₃,₃ 六个节点便访问了 127 个分区和 72 叶。建议后续深化以这种实例量化搜索代价，记录可审计的剪枝依据，并通过独立同构预言机复查；如果保持完整枚举，也可呈现预算和已探索分区的实测曲线。预算控制的是搜索分区数。时间、内存和任意对抗图不在本次测量范围。此报告对应 V1，后续改动需要按其实际版本复核。

独立脚本、生成样本、上游固定输入与 JSON 原始输出位于本轮目录 /tmp/umber-p13-review-p16/。运行 `python -B /tmp/umber-p13-review-p16/check.py` 可重放本轮命令。核心样本生成器、命令、观察值和固定数据链接已随本报告保留。
