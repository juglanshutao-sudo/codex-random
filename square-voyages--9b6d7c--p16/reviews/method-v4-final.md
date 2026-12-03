# P16 方法与实现独立终验 · V4

批次 `create_batch 20261202-9b6d7c`，非 Dot，评审任务 `/root/review_method`。冻结提交 `d49363e1eacf240d265e7cd3fcc21a2b565d9398`，项目树 `d830ca5db0a55c6ef26ea3909249054f112bc52e`。Linux x86_64 6.18.64，Python 3.12.14。按 git ls-tree 对全部 50 个文件核对 blob 哈希后复制到隔离目录。

## 旧变异与完整重建

重新执行 method-final.md 中只将 `cert['base_period']='0'` 的故障注入，改用 `python -B -O`。V4 在第一个样本即抛出 `base_period: got '0', expected '1'`，仅有 CSV 表头，数据行数为 0。正常及优化模式均重建 450 行，和冻结 CSV 逐字节相同。独立以 1/gcd(|dx|,|dy|) 定义基环面周期，390 个闭返样本中有 117 个时间正确、273 个提前，60 个顶点样本单列。V3 的特定缺陷已关闭。

```sh
python -B -m unittest discover -s tests -p 'test_*.py' -q
python -B tests/experiment.py > normal.csv
python -B -O tests/experiment.py > optimized.csv
cmp normal.csv evidence/experiment.csv
cmp optimized.csv evidence/experiment.csv
python -B tests/audit_v4.py > audit.txt
cmp audit.txt evidence/v4-field-audit.txt
python -B study.py > six.json
cmp six.json evidence/order-study.json
python -B study.py --html > six.html
cmp six.html static/order-study.html
```

8 组单元测试通过，实际 450 行实验生成器的 20 项定向注入结果与原件相同，包括具有正确 JSON 类型、但值错的原始方向、倍速情形的基周期、穿边次序、像列、轨道、角点类与拓扑，以及多分量和多余字段。原始六例的证书及独立网页均逐字节重建，六个手算时间仍为 2、1/2、1 与 1、1/4、1/2。

## 额外的字段与规模试验

独立遍历三份证书。前两份为 examples/three-square.json、examples/vertex.json，第三份用 h=[2,1,3,4]、v=[3,2,1,4]、第 4 格、起点 (1/5,2/9)、速度 (−2,4)。为每个标量或空数组各取一份深拷贝，仅将该值改为对象；另分别删除每个顶层键。262 个叶值变异及 36 次顶层字段删除均被拒绝。对未知输入参数或受损输出，实验生成器使用独立原始输入重建期望值并比较 JSON 类型。

额外取四个 24 格极限输入，h 为整圈右移、v 为恒等、起始格 24，起点 (499999999/999999999,500000000/999999999)，速度分别为 (31,32)、(−32,31)、(0,−32)、(32,−32)。再以 Random(1604) 生成 120 个 1 至 9 格的置换对、正负速度与含顶点机会的有理起点。共 124 份证书、3967 个航段通过完整局部步进与角绕行复核，最长单例为 1513 段。逐份另验基周期、闭返时刻=轨道长度/gcd、像列最后一步返回初格、顶点类角的总数=4×格数。

本次方法终验针对发布的 450 行研究、六例教学表与程序承诺的整数速度及内部有理起点。闭返与首触边界、证书字段及原始比较数据通过。
