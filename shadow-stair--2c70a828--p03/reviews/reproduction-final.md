# P03 V3 独立复现与反例终验

冻结提交 `b83231663868fd6f1f75f11f0aebf1971145a61f`。批次 20261202-2c70a828。评审人 /root/reproduction，没有参与项目实现。由审查取件脚本从指定提交读取 `shadow-stair--2c70a828--p03` 的文件，所有复算在独立临时目录进行。环境为 Linux x86_64，CPython 3.12.14、NumPy 2.3.5、mpmath 1.3.0、Matplotlib 3.10.8，BLAS 固定单线程。

终验通过。原先的独立最小面覆盖算式复查 41,011 个族的下影、超额及距离，输出三文件逐字节相同。V3 新增 family 能接收 K₄,₄，给出达到最小影 7 的四步证书。自制两组额外三元输入，各枚举全部 15,504 个同层终点作双重最小化（先影大小，再替换距离），其结果为 (8,1) 和 (8,2)，与可操作入口一致。实走这些证书中的每次删边和补边并核对终点。对路径补图新取 n=4、10、17、33，family 和 path 两个入口分别求得超额一的距离 1、7、14、30。n=3 被正常拒绝。

图论上，构造 m=C(n−1,2)，任一最优图必须是遗漏一个点的完整团，故要替换的边数等于该点在原图里的度；路径补图的最小度 n−3。此项证明适用 n≥4、k=2，一般 k=3 的行为仍只以穷举和所给单族证书为准。family 与 layer 的预算和分母不同，报告在各自口径下可复现。

## 重放命令

下列命令在本批次环境中执行。将 [V1 独立评审](reproduction-v1.md) 末尾的 Python 脚本保存为 `baseline.py`，将本文末脚本保存为 `final.py`，均放在取出的项目目录。请选用新的临时目录，使新输出目录尚不存在。

```sh
python /tmp/umber-extract.py b83231663868fd6f1f75f11f0aebf1971145a61f shadow-stair--2c70a828--p03 /tmp/umber-reproduction-v3/P03
cd /tmp/umber-reproduction-v3/P03
OPENBLAS_NUM_THREADS=1 python -B baseline.py
OPENBLAS_NUM_THREADS=1 python -B final.py
```

## 原复核程序在 V3 上的实际输出

```text
sweep 0 {
  "output": "/tmp/umber-reproduction-v3/P03/rerun",
  "layers": 42,
  "families_checked": 41011,
  "excess_one_families": 25141,
  "empty_slices": 21,
  "falsifying_slices": 8
}
byte-equal families.csv.gz True
byte-equal layers.csv True
byte-equal witnesses.json True
shadow-cover oracle 42 layers 41011 families [(1, 14375), (2, 10159), (3, 607)]
K4,4 edges 16 shadow 8 minimum 7 distance 4
boundary ('layer', 5, 1, 3) 0 minimum 1 selected 0
boundary ('layer', 6, 3, 5) 2 shadow: this layer exceeds the 7,000-family exact-enumeration limit
boundary ('layer', 8, 2, 16) 2 shadow: choose 1 ≤ k ≤ n ≤ 6
```

## V3 专项复核的实际输出

```text
K44 m 16 excess 1 distance 4 shadow after 7
new triples 31 m 5 excess 2 distance 1 shadow after 8
15504-target enumeration (8, 1)
new triples 78 m 5 excess 4 distance 2 shadow after 8
15504-target enumeration (8, 2)
path complement n=4 m 3 excess 1 distance 1 shadow after 3
path complement n=10 m 36 excess 1 distance 7 shadow after 9
path complement n=17 m 120 excess 1 distance 14 shadow after 16
path complement n=33 m 496 excess 1 distance 30 shadow after 32
path n=3 2 shadow: certificate generation supports 4 ≤ n ≤ 128
```

## V3 专项复核代码

```python
import itertools as it, pathlib,json,random,sys,subprocess
P=pathlib.Path
def cli(*args):return subprocess.run([sys.executable,'-B','shadow.py',*map(str,args)],capture_output=True,text=True)
def shadow(f,k):return {face for member in f for face in it.combinations(member,k-1)}
def run(d,label):
 P('input-final.json').write_text(json.dumps(d));r=cli('family','input-final.json');r.check_returncode();z=json.loads(r.stdout)
 origin={tuple(sorted(e)) for e in d['family']};x=origin.copy()
 for step in z['replacements']:
  remove,add=tuple(step['remove']),tuple(step['add']);assert remove in x and add not in x;x.remove(remove);x.add(add)
 assert len(z['replacements'])==z['nearest_distance'] and x==set(map(tuple,z['nearest_family'])) and len(shadow(x,d['k']))==z['minimum_shadow']
 print(label,'m',len(origin),'excess',z['excess'],'distance',z['nearest_distance'],'shadow after',len(shadow(x,d['k'])))
 return z
k44=json.loads(P('examples/k44.json').read_text());assert run(k44,'K44')['nearest_distance']==4
# Check a new 3-uniform case without the program's face-support representation.
faces=list(it.combinations(range(1,7),3))
for seed in (31,78):
 raw=random.Random(seed).sample(faces,5); d=dict(n=6,k=3,family=raw);z=run(d,'new triples '+str(seed))
 best=min((len(shadow(f,3)),len(set(raw)-set(f))) for f in it.combinations(faces,5))
 assert best==(z['minimum_shadow'],z['nearest_distance']);print('15504-target enumeration',best)
for n in (4,10,17,33):
 edges=set(it.combinations(range(1,n+1),2))-{(i,i+1) for i in range(1,n)}
 z=run(dict(n=n,k=2,family=sorted(edges)),'path complement n='+str(n))
 cert=json.loads(cli('path',n).stdout);assert z['nearest_distance']==cert['nearest_distance']==n-3
print('path n=3',cli('path',3).returncode,cli('path',3).stderr.strip())
```
