# 独立评审一 · 研究问题与参照

审阅 `20a75a79`，Linux x86_64、CPython 3.12.14。从该版本的 BRIEF、die.py、测试和扫描记录核验。冻结的树中没有项目 README。17 面平均省位超 20% 的预测成立，短预算下输出的区间则无法直接判定某些面数是否持平。

## 文献与对照

Lumbroso 给出 FDR 及单次均匀抽取的公平位成本。Caesar 示例逐步核验固定比特、整块重抽和回收三种算法，正好对应项目中两种方法第一次拒绝后不同的状态。Saad 等的 FLDR 面向一般离散权重，论文分别评估位成本、内存及运行时间。项目的附加分析在于有限预算时每面的无条件质量与逾时质量、同一位串的两法轨迹。这里比较的是公平独立位、每次重新开始抽取的成本，未测运行速度。[Lumbroso](https://arxiv.org/pdf/1304.1916) · [Caesar](https://www.caesarverifier.org/docs/getting-started/zoo/fast-dice-roller/) · [Saad 等](https://proceedings.mlr.press/v108/saad20a.html)

## 独立证据

`python3 -B -m unittest` 通过 4 项，`python3 -B experiments/v1.py | cmp - evidence/v1-scan.csv` 退出 0。以下两组命令从项目目录运行。

```sh
python3 -B die.py 15 4 --bits 1111
python3 -B die.py 17 6 --bits 100010
```

15 面拒绝后两法都回到宽度 1、编码 0，整块法均值为 64/15，但程序给出的回收节省比例范围为 0% 至 4.785156%。这一区间包含真值，单靠它无法证明“完全持平”。17 面、6 位时，两法的截断均值均为 175/32；逾时率分别为 15/32、13/64。因而，“截断平均相同就代表预算风险相同”有具体反例。

独立将余数按重复周期分组，加和还未停止的概率，得到无限期望的精确分数。以下代码的结果为 6 面 FDR 11/3 对整块 4，15 面两法均 64/15，17 面 FDR 98/17 对整块 160/17，节省 31/80 即 38.75%。另对 1 至 64 面和预算 0、6、14、64、256 校核，精确值均落入程序给的上下界。持平面数全表是 1、2、3、4、7、8、15、16、31、32、63、64。

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
from die import distribution
for n in range(1,65):
    seen, sums, r = {}, [F(0)], 1 % n
    while r and r not in seen:
        j = len(sums)-1
        seen[r] = j
        sums.append(sums[-1] + F(r, 1 << j))
        r = 2*r % n
    e = sums[-1]
    if r:
        a = seen[r]
        L = len(sums)-1-a
        e = sums[a] + (sums[-1]-sums[a])/(1-F(1, 1 << L))
    k = (n-1).bit_length()
    block = F(k*(1 << k), n)
    if e == block or n in (6,17):
        print(n, e, block)
    for b in (0,6,14,64,256):
        z = distribution(n,b,'fdr')
        assert z['expected_low'] <= e <= z['expected_high']
PY
```

## 要求作者处理

- **优先级高**。完整回答 BRIEF 提出的“哪些非二次幂仍持平”。建议给出精确周期或等价证书，并保留有限预算上下界作为交叉检查。二次幂无需重抽；剩余宽度 r=2^k−n 为 1 时，两法在失败时状态完全一致。若 r≥2，首次拒绝后 FDR 会在至多 k−1 个追加比特内得到下一次接受机会，整块法要再读 k 位。任一预算 b，均匀采样需给各面相等整数个长度 b 的字符串，最少逾时数为 2^b mod n，FDR 达到该下界。因此上面的严格优势不能被其他深度抵消。建议实测输出精确的 17 面节省，并能区分 15 面持平和 6 面仅节省 1/12。
- **优先级中**。在用户说明中用 17 面、6 位这个同均值反例解释截断平均、完整平均、预算逾时三种问题。加上 n=1 时不消耗位、零分母节省比例无定义的约定。冻结版本的输出已有数据，缺少将三者用于选择预算的说明。
