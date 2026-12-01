# 伴随磁带

给程序语言学习者的反向自动微分实验。写一张有序计算图，选定输出的加权方向，逐行核对一个操作数通过哪条边收到多少梯度，以及广播在哪些轴上累加。

## 第一次回放

在本目录运行，已实测 Python 3.12.14、NumPy 2.3.5。新环境可先执行 `python -m pip install -r requirements.txt`。

```sh
python -B run.py examples/branches.json
python -B run.py examples/branches.json --seed '[0,1]'
python -B run.py examples/scalar.json --direction '{"b":1}' --json > replay.json
python -B verify.py
```

第一个例子有两行输入和三个偏置。每个元素计算 `z = x + b`、`y = z*z + z`，然后把每行的 y 求和，得到输出 `[18,34]`。余切量 `[2,-1]` 表示希望求第一行输出的两倍减去第二行输出的导数，所以反向时每行的种子分别是 2 和 −1。

试着先算 z 左上角的伴随。该处 z 为 3，从加法那条边收到 2，从乘法两个位置各收到 6，合计 14。在回放中找到 `square` 的两个位置，看同一个累加器如何从 2 变 8 再变 14。继续向前追到 x，其每一行只有一个元素，须沿第 1 轴相加，得 `[[26],[-19]]`。b 横跨两行，沿第 0 轴相加，得 `[5,3,-1]`。换成第二条命令后，仅第二行输出参与求导，b 的梯度变为 `[9,7,3]`。

方向 d 与梯度的内积给出所选加权输出在 d 方向上的变化率。第一条命令的方向检查得到 48，中心差分偏差约 4e-10。JSON 回放报告可用任何文本工具重新打开；重跑同一图和参数可重新计算。实际完整终端记录见 [demo.txt](evidence/demo.txt)。

## 自己写图

复制 [branches.json](examples/branches.json) 或 [scalar.json](examples/scalar.json)。根对象的 `inputs` 将输入名映射到有限实数或矩形数组。节点名使用 ASCII 字母、数字、下划线，首字符不能是数字。`nodes` 按求值顺序列出 `id`、`op`、`args`，每个名称只能定义一次，操作数可以重复。每一行必须是可执行的，包括不连向选定输出的节点。

| op | 参数 | 计算 |
|---|---|---|
| add / sub / mul | 两个名字 | 逐元素加、减、乘，按 NumPy 尾轴规则广播 |
| sin / tanh | 一个名字 | 逐元素正弦（弧度）、双曲正切 |
| sum | 一个名字 | 默认求所有元素之和；可加整数字段 axis，支持负轴，移除该轴 |

`output` 可以是任一已命名的输入或中间结果。标量输出默认种子为 1，向量或更高秩需要同形状 `seed`。可选的 `direction` 把部分输入名映射到同形状扰动方向，省略的输入方向为零。至少给出一个非零分量才能做方向检查。输入与所选输出不连通时，其梯度为零。错误消息指出节点或字段，进程返回码 2；方向检查超出容差返回 1，计算成功返回 0。

## 检查方法和边界

`forward` 保存每个命名值及其形状。反向从输出回到输入，报告每个可达算子的伴随；每条边保存操作数位置、归约前贡献、求和轴、归约后的增量和累加前后值。磁带逐次重新建立，适合小图教学。只处理实数 float64、一阶导和上表算子。密集张量的全值回放消耗与记录的数据量有关。

方向检查比较 ⟨Jᵀv,d⟩ 和 ⟨v,[f(x+hd)−f(x−hd)]/(2h)⟩。后者只执行前向图。默认 h 为 1e-5，可用 `--step` 变更；尺度极端时，舍入和截断都可能使差分失真，一个方向也只能检查一次投影。[verify.py](verify.py) 另用 Python math 逐元素推导并核对 32 张不同形状非线性图的全部输出与输入梯度。

## 从一个方向查到每个坐标

```sh
python -B run.py examples/contrasting-rows.json --jacobian
python -B run.py examples/contrasting-rows.json --jacobian --json > replay.json
```

[难例](examples/contrasting-rows.json) 取自本批独立审查。两个样本各有三个输出，四组输入共有十个实数，所以报告包含 6×10 个偏导数。每一行以一个输出坐标为种子做反向计算；每一列只扰动一个输入坐标，执行两次纯前向计算。两种计算共享原值语义，差分不使用任何反向规则。坐标顺序是图中的输入顺序，数组按末轴最快遍历。报告内 `rows` 和 `columns` 给出完整坐标，`reverse` 和 `centered` 保留两组数值，`failed` 列出超过容差的零基行列对。

例如第 0 行对应输出 o[0,0]，沿 x[0,0,0] 的偏导是 −24，沿 b[0,0] 的偏导是 14，沿孤立输入 dead 的偏导为零。全部 60 项与单独编写的标量公式核对。测试还故意把加法反向的两项贡献改为 2 和 0；方向 (1,1) 得到正确的投影 2，逐坐标检查准确指出两个错误。原始数值见 [Jacobian 报告](evidence/jacobian.json)。

每侧最多 24 个坐标、总计最多 256 项。对于 m 个输出和 n 个输入，审计额外执行 m 次反向和 2n 次前向。第 j 个输入坐标用 h = step × max(1, |xⱼ|)，分母采用实际可表示的正负点间距，写入 `spans`。两点合并时返回错误。输出中大数相消仍会影响差分精度；每项独立比较误差上限 1e-7 + 1e-5 × |中心差分|。这里的完整覆盖限于给定输入点和这六种算子。

普通方向检查的有效方向（含补零）、步长和输出种子都可从导出的报告读取。可在原图上逐字复演覆盖值，例如：

```sh
python -B run.py examples/branches.json --seed '[3,-4]' --direction '{"b":[1,0,-1]}' --step 0.0002 --json > replay.json
python -B - <<'PYTHON'
import json, subprocess, sys
with open('replay.json') as stream:
    r = json.load(stream)
cmd = [sys.executable, '-B', 'run.py', 'examples/branches.json', '--json',
       '--seed', json.dumps(r['seed']), '--direction', json.dumps(r['check']['direction']),
       '--step', str(r['check']['step'])]
assert json.loads(subprocess.check_output(cmd)) == r
PYTHON
```

## 来源与进度

本项目程序、图、数据和教程均为本次原创，采用 [MIT 许可](LICENSE)。唯一第三方运行依赖 NumPy（BSD-3-Clause），按 [requirements.txt](requirements.txt) 安装。三项参照的实读范围、工作流、技术差距和预定验收见 [立项目标](docs/design.md)。

| 轮次 | 实际目标与证据 | 当前余项 |
|---|---|---|
| V0 | [最小探查](evidence/probe.py) 在整数例上检验共享与双向广播，[原始输出](evidence/v0.txt) | 当时仅固定图 |
| V1 | 通用 JSON 图、逐边重放、CLI 换种子、保存报告、方向差分与独立公式校验。[验证记录](evidence/v1.txt) | 独立产品评审发现输入与回放缺口，见后两轮 |
| V2 | 复现并修正重复 JSON 键、混合布尔张量及方向报告缺失，图与命令行覆盖均有回归。[修正前](evidence/v2-before.txt) · [修正后](evidence/v2-after.txt) | 核验方向仍限一次投影，由 V3 扩展 |
| V3 | 导出带坐标及步距的完整小型 Jacobian，加入独立逐元素公式与错误局部规则试验。[十组验证](evidence/v3.txt) | 已交冻结候选，待外部复验与主控保存 |

## 独立验收

复验源码为 `e8d36f2f9b4f`，项目树为 `d7fd893870ba`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P14/)。
