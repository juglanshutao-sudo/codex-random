# 稳定子测量分支笔记

给正在学习 Clifford 线路的读者。输入几行门指令，逐门查看带符号的稳定子生成元；遇到随机 Z 测量时，可以先看两个结果的概率和投影态，再沿任选的分支继续。

## 从 Bell 态开始

需要 Python 3.10 或更新版本，仅用标准库。在本目录运行以下两条命令。

```sh
python3 notebook.py examples/bell.circuit
python3 notebook.py examples/bell.circuit --choose 1
```

第一次执行将在文件第 5 行停下，此时两个子分支的联合概率各为 1/2。第二条命令重放结果 1。再测 q1 和 q0 时，读数均为 1，各自的条件概率为 1，整条路径的概率仍为 1/2。生成元 `-IZ` 和 `+ZZ` 的乘积为 `-ZI`，因此 q0 的读数已被确定。把最后一位换成 0 可以核对另一条路径。[完整输出](evidence/bell-one.txt)

```sh
python3 notebook.py examples/phase.circuit --choose 1
python3 notebook.py examples/phase.circuit --choose 10 --json
python3 notebook.py examples/ghz.circuit --choose 0
python3 notebook.py examples/negative.circuit
```

`phase.circuit` 显示 H、S、H 对生成元的依次作用为 +X、+Y、−Y，两次独立的随机选择使最后一条路径的联合概率为 1/4。GHZ 样例从高序号量子位向低序号量子位施加 CNOT。`negative.circuit` 检查一个确定为 1 的初次测量。

## 写入自己的线路

第一行有效指令是 `QUBITS n`，初态为全 0。之后每行接受 `H q`、`S q`、`CNOT 控制位 目标位` 或 `M q`，其中 M 是计算基 Z 测量。ASCII 指令允许小写，井号开始注释。文件名 `-` 从标准输入读取。索引从 0 开始，控制和目标必须不同。

生成元标签从左向右依次是 q0、q1……，例如 `+ZI` 是 q0 上的 Z。测量结果 0 对应 +1 本征值，结果 1 对应 −1。选择串按遇到的**随机测量**顺序记录，确定性测量自动执行。比如 `--choose 10` 表示第一次随机测量选 1、第二次选 0。前缀用完时，程序列出下一次随机测量的可选路径；全程只计算一条主路径及其当前的两个子分支。

`--json` 输出初态、逐步状态、测量条件概率、累计联合概率和最终状态。概率用约分后的字符串保存。状态 `choice_required` 时，顶层 `generators` 和 `joint` 描述测量前的前缀，各子项描述投影后的状态。状态 `complete` 表示线路已走完。两个状态均成功退出。多余的选择位、非法指令、索引、不可读文件及编码错误以状态码 2 返回。教学记录规模限定为 1–64 量子位、4096 条指令、262144 字节 UTF-8 源文件。

## 复核计算

```sh
python3 -m unittest discover -v
sha256sum -c evidence/v0.sha256
```

[数学约定](METHOD.md) · [阶段与原始记录](STAGES.md) · [状态向量独立校验](tests/test_oracle.py)
