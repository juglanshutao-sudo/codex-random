# P06 独立复验通过

评审 `/root/p05`，核对冻结提交 `39f04455033fa71f2c882e2bce4d55e737346efb`。在 P06 项目目录运行，环境为 Linux x86_64、Python 3.12.14。

```sh
sha256sum -c evidence/v3.sha256
python3 -B -m unittest -v
python3 -B ../_lab/batches/20261202-713f199d/reviews/P06/check.py .
python3 -B compare.py
```

12 个散列相符，项目测试 7/7。初审的 14 个素判别式、11 个导子的类数和 121 位整数剪切均再次通过。矛盾的重复 original 与裸 NaN 均退出 2，分别报告重复字段名及非法数值常量，标准输出为空。

另将带矛盾 original、嵌套重复 meta.p、裸 NaN、Infinity、−Infinity 的五份文本分别交给 `desk.py verify -` 与 `desk.py verify <临时文件>`。10 次全部退出 2、标准输出为空且标准错误非空。带单一合法 meta.note 的对照经两个入口均获成功。V2-Q1 关闭。

直接扫描 (a,b,c) 的独立完整性对照覆盖 −8192 到 −1 的 4096 个有效负判别式。106426 个本原代表全部按相同顺序返回，包含符号边界和非基本判别式。复现实跑命令如下。

```sh
python3 -B - <<'PY'
from collections import defaultdict
from math import gcd, isqrt
from forms import classes

cap = 8192
expected = defaultdict(list)
for a in range(1, isqrt(cap // 3) + 1):
    for b in range(1-a, a+1):
        for c in range(a, (cap+b*b)//(4*a)+1):
            if (a==c and b<0) or gcd(a,b,c)>1:
                continue
            expected[b*b-4*a*c].append((a,b,c))
for d in range(-cap,0):
    if d%4 in (0,1):
        assert classes(d)==expected[d], d
print(len(expected),sum(map(len,expected.values())))
PY
```

作者的 V1/V3 对比程序又在 6 个规模上各交替运行 5 次，完整有序表逐项一致。此次本机中位数在 D=−10000000 从 216.20 ms 降至 5.82 ms，在 D=−10000003 从 214.30 ms 降至 4.73 ms。在最小的 D=−23，新实现有约 0.004 ms 的额外开销。时间仅反映本次复测环境。V3 在大判别式上的加速与结果保持均得到复验。

技术结论覆盖约化、正定性与方向、独立证书交接、输入一致性以及本原类表的正确性和已测规模性能。远端保存与批次展示由主负责人核对。
