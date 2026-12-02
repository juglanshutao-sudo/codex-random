# P16 · ProofSlice 独立产品实测

**修订版通过。** 初审发现合法的百分号标识符遭拒或被无提示改名。修订版保留变量名和目标行名，外部 VIPR 检查器接受修复后的切片。

独立任务 `/root/review_systems/P16-product`。受审 Git 修订为 `209e129e1c904568c5494d29c41f55460249126b`，私有运行副本 `/tmp/system-review-p16`。Linux x86_64、Python 3.12.14。使用上游 VIPR `99eec197a49b2bd9ad33c1f4c7afabe93caa6511` 对应可执行文件 `/tmp/7f42-vipr/build/viprchk`，SHA-256 为 `502ef72e5b1aa305e1443aa739e390e83974585d6fe833e956fbaa7fe733db01`。正面参考结果须同时获得退出 0 和成功验证消息。

## 命令行交付与反例

```sh
C=examples/two-shifts.vipr
V=/tmp/7f42-vipr/build/viprchk
python3 proofslice.py audit "$C"
python3 proofslice.py rows "$C"
python3 proofslice.py slice "$C" combined -o review-output.vipr
python3 proofslice.py audit review-output.vipr
"$V" review-output.vipr
python3 proofslice.py slice "$C" leftcost -o review-output.vipr
cmp review-output.vipr evidence/combined.vipr
python3 -B -m unittest discover -s tests -v
python3 crosscheck.py "$V" /tmp/7f42-vipr/examples > review-crosscheck.json
python3 benchmark.py --viprchk "$V" > review-benchmark.json
```

- 原证书包含 3 条模型行、8 条推导和一个可行解。重开切片得到相同 3 条模型行、5 条推导和新主张 `range 1 inf`。映射为 4→3、5→4、6→5、8→6、9→7。外部检查器验证成功。选局部分支 leftcost 时返回 5，给出未解除的 left 假设，既有导出与样本逐字节一致。无效解、错误解支、退休后引用和末行错误由 12/12 个通过的单测覆盖。
- 复跑 21 条交叉检查记录，16 条成功（含重复源文件和对应切片）、3 条破坏性输入在本地及外部均被拒、2 条未完成输入本地退出 3。比对 `crosscheck.py` 可见后两条没有调用上游。读取 `calculus.py`、`vipr.py`、`proofslice.py` 并按规范逐项对照有向线性组合、上下取整、假设消解、重编号及目标改写。[VIPR 1.1 规范](https://github.com/scipopt/vipr/blob/99eec197a49b2bd9ad33c1f4c7afabe93caa6511/cert_spec_v1_1.md) · [上游检查器](https://github.com/scipopt/vipr/blob/99eec197a49b2bd9ad33c1f4c7afabe93caa6511/code/viprchk.cpp)
- 额外构造 VIPR 1.0 连续变量、模型 `x = -2/3`、最小化 x、可行点 x = −2/3，最后以 `{ lin 1 0 1 }` 重证等式。本地和上游均验证区间 [−2/3,−2/3]。等式无侧选时退出 5，选择 lower 和 upper 后两份切片分别得到 `range -2/3 inf` 和 `range -inf -2/3`，外部均证实。另以整数模型 x = −2/3 强行用 lin 推出 x ≤ −1，两方均在首个错误推导拒绝，本地会给出前提、权重与行名。
- 完整复现 24 次进程内测量与 8 次外部核验。64 行稀疏、800 行稀疏、800 行 8 位链、800 行 160 位链的保留/释放 Python 峰值中位数（字节）分别为 108355/37279、1111543/260279、1126779/261603、1152627/261915。四个源、四份切片均获上游验证。该实验支持紧密寿命提示的构造例，未覆盖真实大规模 SCIP 证明或缺失寿命提示的数据。

## 可复现问题

**中，百分号分词错误使合法证书不可处理或导出错误标识符。** 规范允许文件开头出现以 % 开头的注释行，变量名和行名是空白分隔的标识符。以下三个修改一次只改一处。

```sh
sed 's/unused G/basis%a G/' "$C" > label.vipr
"$V" label.vipr
python3 proofslice.py audit label.vipr
sed 's/shift cost/shift hazard%rate/' "$C" > variable.vipr
"$V" variable.vipr
python3 proofslice.py slice variable.vipr combined -o named.vipr
head -n 4 named.vipr
sed '/^INT 1/i % arbitrary' "$C" > misplaced.vipr
python3 proofslice.py audit misplaced.vipr
"$V" misplaced.vipr
```

上游接受前两个源。针对首个输入，ProofSlice 退出 2 并错误地将下一行 left 当作当前行的方向。针对第二个输入，本地切片退出 0，但导出 VAR 行为 `shift hazard`，丢失 `%rate`，使研究者不能按原符号名将变量关联回模型。第三个输入的文件中段注释被本地接受，上游退出 255。问题出自 `Tokens.__init__` 对每一行的 `split('%', 1)`。应仅在允许的文件头上下文识别注释，保留其他位置的标识符原文，并增加基于上述输入的源文件及输出复验。

外部检查器对某些合法十进制值有实现差异。将样例第一条模型行的 RHS 从 1 换成 1.0，本地按规范读为精确值 1，上游检查原始输入失败。本项不构成本地算术错误。现有项目承诺的核心是给所支持的切片提供上游可核对的独立输出；百分号改名属于需要修正的输出完整性问题。

## 修订版独立复验

修订 `589eeac91c6aa5d103c3360cf3805c17159e9f87`，在新的私有副本 `/tmp/system-review-p16-final` 重做初审的三项反例。合法的 `basis%a` 行及 `hazard%rate` 变量在本地和上游均通过。以同时含这两个标识符的源输入执行 `python3 proofslice.py slice both.vipr 'basis%a' -o both-out.vipr`，结果为 352 字节、五条推导，两处标识符逐字保留；重开和上游均验证 [1, +∞)。错误位置的注释本地退出 2，上游退出 255。另检验合法行边界注释及变量名前置百分号，两者判断一致。

完整单测 15/15；以同一上游执行本报告的 crosscheck 与 benchmark 命令，25 条记录中本地 19 次成功、4 次 invalid、2 次 incomplete。四组性能对照再次完成全部 24 次样本，8 份源/切片外部核对成功。初审的中等问题关闭，未发现所测范围内未修复的证明或导出错误。
