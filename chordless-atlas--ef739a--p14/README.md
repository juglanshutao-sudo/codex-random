# 弦图见证 · Chordless Atlas

给出一张简单无向图，看最大基数搜索怎样访问每个分量。弦图得到可逐步删除的顶点次序；含有诱导长环的分量得到一圈有序顶点。把证书交给另一支只读原图与 JSON 的程序，可以独立复核每一项结论。适合学过图遍历、想亲手核对弦图判据的读者。需要 Python 3.10+ 标准库，在本目录运行。

## 从三个分量开始

```sh
python3 atlas.py explain examples/reading-room.json
python3 atlas.py solve examples/reading-room.json > room.proof.json
python3 verify.py examples/reading-room.json room.proof.json
```

工作图由五边形、连接五个角的中心点、挂在 A 上的叶子，以及另外两个独立分量组成。搜索优先选择与已选顶点连接最多的未选点，同分按顶点字符串的 Unicode 顺序选。首分量从 A、B 走到 hub，这时 hub 已有两个已选邻居。把顺序倒过来考察 E 时，剩下的邻居 A 与 D 缺边。程序实际输出 E–A–B–C–D–E；中心点在环之外，五个角之间没有对角线，所以确实构成反例。

第二个分量由两块三角形共享边 L–M。程序先删除 N，余下邻居 L、M 相连；再删除 M，此时 K、L 相连。对孤点 quiet desk，消除序只有它自己。核验结果为 `valid: 3 components, 1 with an induced cycle, chordal=false`。只要一个分量有反例，整图即为非弦图。

## 验证与改图

```sh
python3 atlas.py explain examples/joined-cliques.json
python3 atlas.py solve examples/petersen.json | python3 verify.py examples/petersen.json -
```

第一个是 NetworkX 文档中的六点有弦图示例。核对首步消除 6 后，3、4、5 之间三条边都存在。第二个把 Petersen 图送进单独验证器，将复核一个五点反例。完整证书均在 [examples](examples/)；各步顺序、MCS 分数和输出可对照 [运行记录](evidence/v1-workflow.txt)。

试给五边形增加 E–C。原证书仍包含整条五边形，此时已失效。重新分析可找到另一个诱导环。

```sh
python3 - <<'PY'
import json
from pathlib import Path
g = json.loads(Path('examples/reading-room.json').read_text())
g['edges'].append(['E', 'C'])
Path('one-chord.json').write_text(json.dumps(g))
PY
python3 verify.py one-chord.json examples/reading-room.proof.json
python3 atlas.py explain one-chord.json
python3 atlas.py solve one-chord.json | python3 verify.py one-chord.json -
```

中间第一次核验会退出 2 并指出 E 的环内邻居发生变化。再补上 A–C 就把五边形三角化；五角的诱导子图、加入万能顶点后的子图与挂叶都符合弦图判据。

## 数据与证书

输入必须恰有两个数组 `vertices`、`edges`。顶点是唯一、非空的可打印 Unicode 字符串（包括含普通空格的名称）。每条边是两个已声明顶点的数组，自环或重复无向边报错。空图和孤点均可用。文件为 UTF-8 JSON；文件名 `-` 代表标准输入。生成命令将 JSON 写到标准输出，供重定向或传递给另一进程。两种正确的图判定均返回 0，格式错误与证书不成立返回 2，诊断写至标准错误。

凭据保存格式标识、整图布尔结论、每个分量一条记录。kind 为 peo 时 vertices 列出该分量的全部顶点，先出现的先删除；kind 为 hole 时顶点按环序列出一次，最后与最前端相连。验证器允许正确证书的其他顺序及环方向。全图证书若缺少一个分量也会失败。验证器检验当前图上的数学结论，所以同一证书也能用于保留这些性质的图编辑。

## 算法与复现

MCS 用堆维护邻居数，得到的反序若满足完美消除序，就返回排列。生成器检查每点的后继邻居是否都连接到最早的后继邻居：按序从末端归纳即可推出后继邻域为团。遇到失败，在该分量尝试一个中心点 v，去掉 v 和全部邻居。若余下某个连通块的边界中有两个不相邻点 a、b，在连通块与 a、b 内找最短路。最短路没有捷径，内部又都不与 v 相邻，连回 v 就产生无弦环。任意真实诱导环的顶点可充当这样的 v，所有中心的尝试保证找到见证。程序给出一个反例，环长取决于搜索顺序。

MCS 堆的时间开销为 O((n+m) log(n+1))；字典和邻接集合按平均常数查找估计。额外的邻居排序和负证书构造有独立成本。坏情形下，会对多个中心重复遍历连通分量并枚举边界点对。独立核验正证书逐点检查余邻居的每一对，稠密图最坏 O(n³)。工作图保存在内存中。面向教学的轨迹会打印全部顶点与邻居，输出量随图增长。

```sh
python3 -B evidence/spike.py
python3 -B -m unittest -v
```

[参照、假设与验收条件](EVIDENCE.md) · [迭代与原始证据](ITERATIONS.md)。P14 负责人 `/root/p14`。实现、测试和工作图由本项目创作，外部文档图例已标明出处。
