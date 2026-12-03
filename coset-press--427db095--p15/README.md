# 陪集排字台 · Coset Press

给出群的生成元、关系和一个子群，构造其右陪集表。每次引入新行、两行被关系强迫相同、以及重合导致的后续合并都保存在一份可重放的 JSON 文件中。

## 第一次排表

Python 3.10+，标准库。进入本目录运行。Graphviz 仅用于自行渲染 DOT，V0 的历史对照实验另需 SymPy 1.14.0。

~~~sh
python press.py build examples/triangle.pres --out triangle.json --dot triangle.dot
python press.py show triangle.json
python press.py trace triangle.json
python press.py replay triangle.json --step 9
python press.py replay triangle.json --step 10
python press.py walk triangle.json tst
python press.py verify triangle.json
python press.py build examples/triangle.pres --subgroup --out regular.json
python press.py show regular.json
~~~

三角形的对称群采用 s²=t³=(st)²=1，H=〈s〉。第 1 行是 H，表中每一格表示 (Hg)·x=H(gx)。在闭合表的第 1 行顺着 t、s、t 行走，紧凑行号依次为 1、2、3、1，因此 tst 属于 H。切换为平凡子群后指数从 3 变为 6。图只画正生成元，反向遍历相当于对应的逆元。双圈是基点。

![三个右陪集之间由 s 和 t 标记的转移](evidence/triangle.png)

第 9 步，关系 stst 将临时行 7 与 1 合并。此时从合并后的原号 1 沿 T（t 的逆元）可抵达临时号 4、6。因为右乘 t⁻¹ 必须是函数，第 10 步将 6 合入 4。用 replay 比较这两帧，或只读这一段记录。

~~~sh
python press.py trace triangle.json --start 9 --count 2
~~~

## 写一份表示

先写一次 `generators s t`。每个生成元使用一个小写英文字母，其大写形式表示逆元。从左到右写乘积，单位词写 `1`。例如 `stST` 表示 st s⁻¹ t⁻¹。每个 `relator WORD` 都要求该词在每个陪集上成为恒等变换。每个 `subgroup WORD` 都将该词加入基点的稳定子生成条件。可以使用多个关系/子群行或完全省略它们，# 后是注释。等式 u=v 输入为词 uv⁻¹。完整样本见 [examples](examples/README.md)。

`--subgroup s t` 用两词替换输入内的全部子群生成词。`--subgroup` 后不跟词时选平凡子群。`show`、`walk --start N` 和 DOT 均使用紧凑行号，`trace` 与 `replay` 用稳定的临时行号，`show` 的 raw 列连接两者。从非基点开始时只查询陪集移动，成员字段为 null。

## 到达预算时

~~~sh
python press.py build examples/free.pres --limit 4 --out unfinished.json
python press.py show unfinished.json
python press.py walk unfinished.json XX
~~~

行预算统计所有已经分配过的行，包含随后被合并的行。默认 256。例中 status 为 partial，index 为 null，第 3 行的 X 是首个未定义转移；词 XX 在第二个字母处停止。没有走回基点的部分路径未必能判非成员，后续合并仍可能把它送回基点。已由历史证实走回基点的词可以判定属于 H。可提高预算从输入重新构建。部分表与闭合表都成功写档、返回退出码 0；自动化读取 status。输入或校验错误返回 2。

## 校验与复演

~~~sh
python -B -m unittest -v test_press
python -B demo.py my-demo
python -B evidence/v0.py
~~~

`demo.py` 重建五份归档，加上两个连锁合并快照、三角群 DOT、逐步导览以及置换核对报告。[现成导览](evidence/walkthrough.txt) · [逐格置换对照](evidence/oracle-report.json) · [测试输出](evidence/v1-tests.txt)。可用 `dot -Tpng my-demo/triangle.dot -o my-demo/triangle.png` 渲染。

枚举器前向扫描。未知格引入新临时行，同时绑定逆向边；已知词尾强制回到起点，用合并队列处理所有冲突列，逐行执行直到表闭合。独立的 certificate.py 保留**原始定义边**，以显式分区重建每一刻的关系，从声明的词和出发点重新证明每次等同，最后重新压缩并检查对称转移和所有关系。由于每个新节点都是某条已知路径的延伸，且每次等同都有群关系或子群依据，归档给出所有临时行到真实陪集的映射。闭合表反过来给出一个传递作用，其基点被 H 固定。两个方向都保持基点和生成元箭头，因此闭合表与目标陪集作用一致。逐行关系闭合本身只能验证一个群作用，V0 展示仅用它可以接受错误的单行表。

oracle.py 另用三角形、正方形和四点置换，枚举群元素并构造具体子集 Hg，逐格核对右乘及所有长度不超过 4 的词的成员判定。该检验不读取历史，也不实现 Todd–Coxeter。表可能比本项目的教学样例大得多；验证器为便于审查每步重建边集，大表的重放成本较高。

[立项与实验预言](evidence/protocol.md) · [参照来源](REFERENCES.md) · [版本记录](HISTORY.md)
