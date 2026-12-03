# P03 独立评审 · 研究问题与已有工作

2026-12-03 UTC，独立评审者 `/root/research_lit`。Linux / CPython 3.12.14。对照 P03 立项书审查 V1。SHA-256 为 `ring.py ef7c46dc406a92eac0ce3d6057740798046207899f98ccbb048a935a84e9d5a4`、`transfer.py c7f884bee8273fc5e2b45e00603a8c1e55da60edc087223fa1421979a95f3947`、`experiment.py a823f555ac17ec104749dd23aba320ba318fa9305f243acb5ace9bbafe406056`、`README.md 73e2f39af02c6df8cd7d5af31b790c06834837598737c19f7cd0faac559fa25f`。

Jeras 与 Dobnikar 的 §4.4 同时给出自由端点的矩阵元素总和及循环边界的对角元素之和。Powley 与 Stepney 比较齐性构形的两种计数。Mariot 等考察满射自动机中周期构形前像的最小周期及重数。P03 的对象是固定起点、有编号、给定环长的所有前像，覆盖非满射规则和非齐性观测。已有公式归属清楚，独立枚举、边界虚增逐目标统计以及证人回放构成这里可复现的实验产物。[Jeras 与 Dobnikar §4.4](https://rattus.info/al/files/preimages.pdf#page=13) · [Powley 与 Stepney](https://www-users.york.ac.uk/~ss44/bib/ss/nonstd/jca11.htm) · [Mariot 等](https://lucamariot.org/publication/mldf-naco-2017/)

从项目目录实际运行以下命令，指标和两张完整原始表逐字节匹配。

```sh
python -B experiment.py /tmp/2ead-lit-p03
cmp /tmp/2ead-lit-p03/summary.json evidence/summary.json
cmp /tmp/2ead-lit-p03/groups.csv evidence/groups.csv
cmp /tmp/2ead-lit-p03/targets.csv.gz evidence/targets.csv.gz
python -B - <<'PY2'
from ring import query
for n in (1,2,3,4,5,6,7,8,9,10,66,67):
    assert int(query(150,'0',n)['closed']) == (4 if n%3 == 0 else 1)
PY2
```

规则 150 的零目标需要连续三位异或为 0。给定头两位，第三位是前两位的异或，故所有延拓的周期都整除 3。在 3 的倍数环长有四个解，其他环长只有全零解。上述额外 12 项覆盖了长度 1、2 的邻位重合。全普查的 32,256 个闭环与正向结果相同，18,534 个可达目标的证人均回放成功；开放端点有 7,122 个闭环下的虚假可达目标。开放系统的输入位数多二，总计数比值 4 由状态数给出，单个目标仍可能相等。任一边界对照或证人回放的分歧即可否定对应实现。[原始逐目标表](../evidence/targets.csv.gz) · [指标](../evidence/summary.json)

**结论**　在声明范围内获得支持。有限枚举支持所列范围的实现精确性，一般公式由标定前像与闭合重叠路径的双射给出。研究定位、文献和边界解释通过。V1 未测量全部长环的直方图，百万格证据针对指定图样。
