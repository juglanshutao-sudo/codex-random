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

## 快速查看大图

```sh
python3 atlas.py summary examples/reading-room.json
```

每个分量打印短摘要。正例给出最大团大小及可核实它的消除步，负例给出缺边、环长和最多四个起始点。以 K 分量为例，M 在被删除时剩下 K、L 两个互连邻居，所以 M、K、L 形成三点团。任何团在其首个成员被消除时都只含该点与它的剩余邻居，因此取各步的最大邻居数加一就得到确切的最大团大小。[混合图摘要输出](evidence/v3-summary.txt)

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

MCS 维护已选邻居数，使用同一套选点与平分判据。如果搜索反序满足完美消除序，就返回排列。生成器检查每点的后继邻居是否都连接到最早的后继邻居：按序从末端归纳即可推出后继邻域为团。遇到失败，在该分量尝试一个中心点 v，去掉 v 和全部邻居。若余下某个连通块的边界中有两个不相邻点 a、b，在连通块与 a、b 内找最短路。最短路没有捷径，内部又都不与 v 相邻，连回 v 就产生无弦环。任意真实诱导环的顶点可充当这样的 v，所有中心的尝试保证找到见证。程序给出一个反例，环长取决于搜索顺序。

### 开销与复核方式

分量密度达到 1/6 时，MCS 按标签排序一次，逐步扫描仍可选择的顶点，时间 O(n²+m)，额外选点状态 O(n)。这里 n、m 指当前分量的点数、边数。稀疏分量继续使用带延迟更新的堆，时间 O((n+m) log(n+1))。生成器用最早后继作父点，枚举缺边时再选择字典序最小的失败见证。负证书构造在坏情形下仍会针对多个中心重复遍历并枚举边界点对。

验证器可单独运行；它从证书末端往前把点加入活动集合，记录各待加入顶点最新的活动邻居 p。加入 v 时，除 p 本身，其余活动邻居都比 p 更早加入。因此只要它们都与 p 相连，就全部落在 p 已经验证过的团中。每条边只需参与常数次集合查找，正证书核验的主体为平均 O(n+m)。公共的分量排序另需 O(n log n)。负证书仍直接比较每个环顶点的实际诱导邻居与它的两个相邻点。

同机对每个规模、图族和版本计时三次取中位数，单独测量内存中的 solve 与 verify，排除读盘、JSON 解析和进程启动。V1 对 K512 的识别与验证分别花费 124.485 和 1845.425 毫秒；更新后为 31.208 和 10.112 毫秒。路径 P512 的验证从 0.457 变为 0.505 毫秒，含 511 点外圈的轮图从 0.444 变为 0.446 毫秒。9 组输入的完整证书指纹逐一相同。K512 的逐步说明输出 1,438,558 字节，摘要输出 271 字节。完整轨迹仍可逐行检查。测量依赖解释器和主机；[V1 原始数据](evidence/scaling-v1.txt) · [更新后的数据](evidence/scaling-v3.txt)。

```sh
python3 -B evidence/spike.py
python3 -B -m unittest -v
PYTHONHASHSEED=47 python3 -B evidence/scaling.py .
```

[参照、假设与验收条件](EVIDENCE.md) · [迭代与原始证据](ITERATIONS.md)。P14 负责人 `/root/p14`。实现、测试和工作图由本项目创作，外部文档图例已标明出处。
