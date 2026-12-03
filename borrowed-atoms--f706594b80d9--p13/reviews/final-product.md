# V3 独立终验 · 借来的名字

审查者 `/root/arts_topics`。2026-12-03 UTC，Debian 13 x86_64，CPython 3.12.14。V3 冻结提交为 `bfe329f1b23a6149953fe0a2483846ec45359012`。从下列归档新建临时目录后运行。核提取、证书重开和地项校核均通过独立子进程调用 CLI。

```sh
git archive bfe329f1b23a6149953fe0a2483846ec45359012:borrowed-atoms--f706594b80d9--p13 | tar -x -C "$review_dir"
```

## 原问题关闭

| 问题 | 独立操作 | 实际结果 |
|---|---|---|
| BA-1，重复键 | 在原成功证书开头另加相反的 status，分别在 trace 里另加相反的 rule、新格式成员里另加 witness_if_deleted | 各以输入错误退出 2，指出重复的键名。原证书和只调整字段次序的证书退出 0，修改一次状态值而保持字段唯一时退出 1。关闭。 |
| BA-2，超长整数 | 使用只含 n 的 JSON 对象，填入 5,000 位正整数、4,301 位负整数、4,300 位正整数 | 前两项退出 2，stderr 说明数值长度超限，均无堆栈。4,300 位合法输入与原证书不同，退出 1。关闭。 |

可以使用 V1 [评审记录](product.md) 内的命令复现两次原始失败，并按下列方式验证旧、新格式的正常回放。

```sh
python3 -B atoms.py replay examples/rebind.nom examples/rebind.certificate.json
python3 -B atoms.py replay examples/cores/borrowed-name.nom examples/cores/borrowed-name.core.json
```

## 混合系统的手工可查反例

将下列内容保存为 `mixed.nom`。保留注释后的空白行。

```text
// independently composed

X = a
X = b
u # V
V = (u v)*W
W = Z
Z = v
[u]u = [v]v
```

运行 `python3 -B atoms.py core mixed.nom --json > mixed.json` 退出 1；在新的 Python 进程运行 `python3 -B atoms.py replay mixed.nom mixed.json` 退出 0。提取出的行号为 5、6、7、8。第 6–8 行强制 V 为 u，第 5 行排除 u。第 3、4 行还组成一个独立的二行矛盾。

独立判定器在 `a,b,u,v,other` 五个值上枚举 X、V、W、Z 的 625 种组合，以名字比较、互换 u/v 和检查 V 不等于 u 编写七个行谓词。最后一行恒真。对 128 个子集分别取存在量词，再比较其逐行删除的结果，得到两组包含极小核，即 (3,4) 和 (5,6,7,8)。对这份输入，四个有名原子外的值不受这次互换影响，选择一个额外原子就能满足任何没有被固定到具名原子的等式分量。这也可由两条独立矛盾链直接验证。反序排列这七行后，CLI 选中原来较短的矛盾，现行号为 8、9。README 关于包含极小性、顺序依赖和最少行数的说明符合实测。

为核内每个删行见证另起 `atoms.py check` 进程，把原始行逐条作为单约束问题，并将见证投影到该行用到的变量。下列五组无解输入共检查 12 个见证、34 次单行判定。每个见证都恰好违反原核中被删除的那一行。

| 复验输入（多行以换行分隔） | 本次核 |
|---|---|
| 上述 mixed.nom | 4 行 |
| 颠倒上述七个约束的行序 | 2 行 |
| 注释和空行，随后为 `f([x]x) = f([y]y)`、`a # [b]a` | 单条 ground 矛盾，删除见证是空对象 |
| 注释，随后为 `[a](b c)*S = [b]T`、`T = wrap(a,Q)`、`Q = d` | 前两条约束，检验绑定、悬置与自由原子 |
| `P = box(Q)`、`Q = (a b)*R`、`R = P` | 三行，有限树 occurs check |

另外，纯注释文件和可满足的 `[a]S = [b]b`、`b # S` 均由 core 与 replay 返回 0。对三行循环核，在删除首行的证明中另给 `P=b,Q=a,R=b`，仍能成功回放。它满足后两行且违反首行，验证器允许其他正确见证。

## 篡改与回归

将混合核的首个见证改为不符合事实的 V=b、把行号换成布尔值、删除反驳轨迹最后一步、重复末位成员、改写输入注释后重用原证书，这五次均退出 1。另在成员对象加入重复键得到退出 2。上述修改均另写文件，在另一个进程重新打开。

`python3 -B -m unittest -q` 的 23 项测试通过。`python3 -B validate.py` 和 `python3 -B validate_cores.py` 的完整 JSON 与已提交原始证据逐字节一致。BA-1 和 BA-2 已关闭，V3 的证书、包含极小核及删行见证验收通过。有限输入检验的结论限定于这些实例，通用完备性仍由引用的理论而非本次实验支撑。
