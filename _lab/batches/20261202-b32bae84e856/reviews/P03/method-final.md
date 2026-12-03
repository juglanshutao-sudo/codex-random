# P03 独立方法评审 B｜罕见尾部、固定缺陷数与批次排列

**审查对象**　V3 提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目树 `fe2f8a8f77c0536d448e0c72b038f6b1f4b38703`。评审基于独立临时目录中的归档，未改动产品源码。V1 原问题见同目录 `method-v1.md`。

**通过。** V1 中正尾部显示为零的问题已关闭。新的排列实验确实保留每一批缺陷总数，并保留了位置相关的原序风险。

11 项测试全部通过。旧主场景从公共入口重算，N=48 时测试数最优 [6]、板数最优 [4]，N=96 时两者均为 [8]。V1 边界 N=512、p=0.000001、k=2、C=510 返回概率字符串 `1.157772687947173E-1459`、正的整数分子，终端输出 `1.1577727E-1457%` 并在零上限下排除 k=2。C=512 的对照返回 `0`、零分子，并接受 k=2。

独立按 48 位掩码计算，各位置在两系列均有 3/48 的边际缺陷率。相邻系列的 48 次中，负载 6 孔有 32 次，12 孔有 16 次；等距系列的 48 次均为 18 孔。超 12 孔的比例分别为 0 和 1。枚举全部 17,296 个三位置组合，6、12、18 孔各占 160、5040、12096 种，重排尾部精确为 756/1081 = 0.6993524514338575。逐项与两个系列报告中的完整负载质量函数核对均相同。独立元件基线允许缺陷数变化，风险 50.13667%；三种模型共用批量、每板容量和组长，仅改变生成位置的假设。CLI 自己生成的报告、从该报告重新打开的报告与归档证据逐字节相同。这些样本频率限于明确给出的循环排列。

## 隔离复验命令

在仓库根目录执行后进入项目临时目录。Python 3.12.14。

```sh
rev=205a1328ba2c4fd500931e969853110ac04c05fa
git rev-parse "$rev:retest-plates--b32bae--p03"
review_tmp=$(mktemp -d)
git archive "$rev:retest-plates--b32bae--p03" | tar -x -C "$review_tmp"
cd "$review_tmp"
python -B verify.py
python -B plates.py examples/spatial.json --batches examples/spatial.csv --output fresh-spatial.json
python -B plates.py fresh-spatial.json --output roundtrip.json
```

## 独立探针

在同一临时目录执行，使用公开入口和归档原始数据。

```sh
python -B - <<'PY'
from collections import Counter
import csv,json,subprocess,sys
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
def cli(s,more=[]):
    cmd=[sys.executable,'plates.py',s,*more,'--output','own.json']
    text=subprocess.check_output(cmd,text=True)
    return json.loads(Path('own.json').read_text()),text
for src in ['rare','rare-zero']:
    result,text=cli('examples/'+src+'.json')
    plan=result['plans'][0]
    print('risk',src,plan['overflow_probability'],int(plan['overflow_count'])>0,result['choices']['within_limit']['candidates'],text.splitlines()[1])
for src in ['reversal','agreement']:
    result,_=cli('examples/'+src+'.json')
    print(src,result['choices']['min_tests'],result['choices']['min_plates'])
def dist(x): return {k:F(int(m),int(x['pmf_denominator'])) for k,m in x['retest_well_counts']}
result,_=cli('examples/spatial.json',['--batches','examples/spatial.csv'])
maskdata=list(csv.DictReader(open('examples/spatial.csv')))
full=Counter(6*len({i//6 for i in pos}) for pos in combinations(range(48),3))
for name,data in result['series'].items():
    observed=Counter()
    for r in maskdata:
        if r['series']!=name: continue
        bits=format(int(r['defect_mask_hex'],16),'048b')
        observed[6*sum('1' in bits[i:i+6] for i in range(0,48,6))]+=1
    assert dist(data['observed']['plans'][0])=={k:F(v,48) for k,v in observed.items()}
    assert dist(data['permuted']['plans'][0])=={k:F(v,full.total()) for k,v in full.items()}
    print(name,observed,'position marginals',set(data['position_defect_counts']))
print('all triples',full,full.total(),F(full[18],full.total()),float(F(full[18],full.total())))
print('archived & reopened',Path('fresh-spatial.json').read_bytes()==Path('roundtrip.json').read_bytes()==Path('evidence/spatial-results.json').read_bytes())
PY
```
