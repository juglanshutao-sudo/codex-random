# 初审 · 长度保证与有序文本的索引代价

在 Linux x86_64、Python 3.12.14 上，以 /root/research_replication 身份从 `a9b4dc391091ad687d845d48fda7cfa3f146d5f5` 的 Git 对象逐文件提取 window-fingerprints--c42c47--p03 至新建临时目录。设置 `OPENBLAS_NUM_THREADS=1`。数值环境为 NumPy 2.3.5、SciPy 1.17.0，绘图使用 Matplotlib 3.10.8。以下是可在仓库根执行的取样命令，此后所有命令均在临时副本运行。

```sh
repo=$PWD
project=window-fingerprints--c42c47--p03
rev=a9b4dc391091ad687d845d48fda7cfa3f146d5f5
trial=$(mktemp -d)
git ls-tree -r "$rev" -- "$project" | while read -r mode kind oid file; do
    mkdir -p "$trial/$(dirname "$file")"
    git -C "$repo" cat-file blob "$oid" > "$trial/$file"
done
cd "$trial/$project"
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$trial/mpl" MPLBACKEND=Agg
```

## 正式实验与异常入口

```sh
python study.py --out rerun
diff -qr rerun evidence/study
python checks.py
python ledger.py examples/left.txt examples/right.txt --k 0 --w 7
```

896 条观测、56 行均值和校准 JSON 与档案逐字节相同；随机秩密度 0.248535。六项测试通过。非法 k=0 的 CLI 退出码 2，给出 `require k,w >= 1, 1 <= bits <= 64 and a known method`。

## 独立顺序实验与定位反例

让 1,024 个词全部不同，k=1、w=7、64 位。同一词表的 BLAKE2b 序压成严格单调流后，连续窗会每步换一个最小值。独立逐窗穷举排序与项目队列给出的选中位置完全相同。

| 输入次序 | 锚点数 | 占可选位置 |
|---|---:|---:|
| 按散列升序 | 1,018 | 99.414% |
| 按散列降序 | 1,018 | 99.414% |
| 固定种子随机置换 | 244 | 23.828% |

同一词频直方图从 23.8% 变成 99.4%；该对照无平局、无重复词、无散列碰撞。论文所讨论的顺序效应和作者重复词试验中的平局效应可以分别制造高密度。构造的排序并非自然语料，测得的高密度没有自然文本发生率含义。

在额外 400 个短文随机试样中，每次独立选择 k∈[1,5]、w∈[1,9]、不同插入位置和邻词，故意仅用 1 比特来研究平局；双循环穷举每一个已选位置对，对比作者按散列桶合并计数。累计 17,434 个同散列位置对，1,467 个通过原词核验，400 次长度恰等于 k+w−1 的插入均存在正确同偏移锚点。

```sh
python - <<'PY'
import hashlib,random
from fingerprint import index,match,aligned
rng=random.Random(44843)
def calc(s):
    b=s.encode()
    return int.from_bytes(hashlib.blake2b(len(b).to_bytes(4,'big')+b,digest_size=8,person=b'text-anchor-v1').digest(),'big')
words=[f'unit{i}' for i in range(1024)]
assert len(set(map(calc,words)))==1024
ordered=sorted(words,key=calc)
shuffled=rng.sample(words,len(words))
for label,dd in [('increasing',ordered),('decreasing',ordered[::-1]),('random',shuffled)]:
    a=index(dd,1,7)
    h=list(map(calc,dd))
    winners=[min(range(i,i+7),key=lambda j:(h[j],-j)) for i in range(len(h)-6)]
    assert list(dict.fromkeys(winners))==a.selected
    print(label,len(a.selected),len(a.selected)/len(words))
pairs=checks=0
for _ in range(400):
    k,w=rng.randint(1,5),rng.randint(1,9)
    z=k+w-1
    pas=rng.choices(words[:8],k=z)
    i,j=rng.randrange(8),rng.randrange(8)
    a,b=[index(rng.choices(words[:8],k=q)+pas+rng.choices(words[:8],k=7),k,w,1) for q in (i,j)]
    matches=[(s,t) for s in a.selected for t in b.selected if a.hashes[s]==b.hashes[t]]
    verified=[(s,t) for s,t in matches if a.grams[s]==b.grams[t]]
    offsets=[s-i for s,t in verified if s-i==t-j and 0<=s-i<=z-k]
    result=match(a,b)
    assert (len(matches),len(verified))==(result['candidates'],result['verified'])
    assert offsets==aligned(a,b,i,j,z,k) and offsets
    pairs+=len(matches); checks+=len(verified)
print('random trials',400,'candidate pairs',pairs,'verified',checks)
PY
```

## 判断和验收

固定取最右最小值的长度保证通过这组新样本。相对 Schleimer 的局部保证，本次按原词验证排除了碰撞；相对 Marçais 的顺序依赖，本次严格单调反例说明即使没有重复也可接近全量；Zheng 的 Miniception 涉及更换选择方案，其性能没有在本次经典算法数据中实测。建议 V3 在密度图增加同词表、随机/单调/逆序对照，验收时 1,024 个不同散列和 w=7 的两个单调行都须选 1,018 个，另提供去平局随机行及可复现种子。
