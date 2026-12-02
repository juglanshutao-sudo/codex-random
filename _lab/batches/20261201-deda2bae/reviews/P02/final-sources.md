# P02 冻结 V3 资料与结论复验

独立评审甲 `/root/science_sources`，2026-12-01 UTC；未参与产品修改。冻结提交 `947511109cf39c7cd95158fb4f8197a02d410587`，项目树 `4080e95193e0f5ee53051a4d38e9d9a74342d03c`。Linux x86_64、Python 3.12.14、SciPy 1.17.0、NumPy 2.3.5。前次审查及原登记指标独立计算程序见同目录 [V1 报告](sources.md)。

**结论：通过。** 资料已修订第一作者为 Martínez-Prieto，第 6.1 节涵盖 PFC 分桶查找；V2 将累加键长与编码取数字节分开，明确二进制单字节案例的调用入口。V3 增加了有来源的词典及可回放的两种合成查询轨迹，文献和数据支持这一区分。[原论文](https://doi.org/10.1016/j.is.2015.08.008) · [IANA 2026c 公有领域原表及字段定义](https://data.iana.org/time-zones/tzdb-2026c/zone1970.tab)

核对系统 tzdata.zi 版本为 2026c；直接由 zone1970.tab 的第三列重提、排序去重，所得 312 行与随附词典逐字节相同。32 组均为 4096 次查询、2048 次命中，三类逻辑字节之和与总量逐行相等。V1 报告的热点反例在 V3 仍给出 308.2583→230.7368 字节。在这份公共词典里，k 从 16 增至 64，文件少 201 字节；均匀查询平均取数增加 212.29 字节，共同组首热点反而减少 46.07 字节。实际访问分布、延迟及物理复制量仍未知。

## 复验命令与输出

下列命令可在冻结目录重放。比较文件放在评审临时目录。

```sh
cd /workspace/intake-deda/snapshots/P02/947511109cf3/lexicon-restarts--deda--p02
mkdir -p /tmp/deda-review-science
python -B - <<'PY'
import csv, hashlib
from pathlib import Path
p=Path('/usr/share/zoneinfo/zone1970.tab')
expected=sorted({r.split(b'\t')[2] for r in p.read_bytes().splitlines() if r and not r.startswith(b'#')})
s=Path('data/zones-2026c.txt')
assert s.read_bytes()==b'\n'.join(expected)+b'\n'
print('source',hashlib.sha256(p.read_bytes()).hexdigest(),'keys',len(expected),hashlib.sha256(s.read_bytes()).hexdigest())
R=list(csv.DictReader(open('evidence/extended.csv')))
for r in R:
    assert int(r['hits'])==2048 and int(r['queries'])==4096
    assert sum(float(r[k]) for k in ('mean_directory_bytes','mean_record_header_bytes','mean_suffix_bytes'))==float(r['mean_encoded_bytes'])
for trace in ('uniform','heads'):
    z={int(r['k']):r for r in R if (r['mode'],r['corpus'],r['trace'])==('front','zones-2026c',trace)}
    print(trace,[(k,z[k]['total_bytes'],z[k]['mean_encoded_bytes']) for k in (16,64)])
print('rows',len(R))
PY
python -B extended.py > /tmp/deda-review-science/v3-extended.csv && cmp evidence/extended.csv /tmp/deda-review-science/v3-extended.csv
```

实际退出码为 0。原始输出如下。

```text
source 77b5e45415fa684fcc42de3421a6b0f15cc9b2c137f258083850346e8f76eea8 keys 312 ec9a80be2ba5f2757260846b0dbf9b5185c1aeb08eb9bc8489f73ea948cb7b80
uniform [(16, '3687', '192.2021484375'), (64, '3486', '404.488525390625')]
heads [(16, '3687', '109.57958984375'), (64, '3486', '63.506103515625')]
rows 32
```
