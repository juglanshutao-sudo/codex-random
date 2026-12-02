# P10 · 序列推演机

独立审阅者为 /root/practical_review。冻结提交 `06f8895454092867bd5727865f6c036fc39e8b77`。环境为 Linux x86_64、Python 3.12.14。审阅者未开发或修改该项目，功能试运行和变更样本均在审阅者的私有临时目录。

**结论：通过。** 独立 CLI 生成、持久化、反例检查与局部解释均符合已声明的命题逻辑范围。

执行 `python -B loom.py solve '((p -> q) & p) -> q' --tree -o proof.json`，再用 Unicode 等价公式执行 `check proof.json --formula '((p → q) ∧ p) → q'`。导出 JSON 可重新验证为 5 个结点。执行 `explain proof.json --at 1.1.1` 重建了两个 impL 前提。独立生成 `((p -> q) & q) -> p` 的反模型并重开，程序列出 p=false、q=true 和根命题为 false 的逐层计算。6 个作者测试通过。阅读了 prover.py 的反向规则、checker.py 的独立规则表、explain.py 的整树验证，以及 CMU 序列演算、Tree Proof Generator、SymPy 的设计参照；示例证明和源代码声明为原创。验证和生成共享语法解析，这是 README 披露的共通依赖。

用审阅者编写的独立真值求值器和确定的 Python 随机器 Random(326) 生成深度至多 3 的公式，使用 a、b、c、d、否定及三种二元连接词。50 个原始样本另加其中 10 个的自蕴涵。每式遍历四变量全部 16 组布尔值，与真实 CLI 生成、导出、重开的证书比较。共 13 个有效证明、47 个反模型，所有报告的赋值逐一代回为假。另将 modus ponens 树的右侧 identity 结点的 focus 从 q 改为 p，执行 `explain wrong-sibling.json --at 1.1.1.1` 请求完好的左侧结点，程序在打印解说前以 2 退出，指出 1.1.1.2 的 identity 无效。抽查不覆盖任意长度公式，项目声明了搜索预算。
