# 参照与来源

2026-12-03 直接读取下列三份仓库原文的固定版本，核对其输入、可观测行为及本作需补上的分派问题。

| 原作 | 在原作可观察到的结果 | 本项目的设计取舍 |
|---|---|---|
| [MRO Atelier](https://github.com/juglanshutao-sudo/codex-random/blob/436ec0b8cd312866dffca63d97bc39883b2d591d/mro-atelier--e9485e--p11/README.md) | 交换 Stamp、Preview 后，Report.render 从三次进入缩成两次。Report.footer 仍经过 Stamp 和 Document | 用器物与介质两条类树制造交叉特化，同时展示适用方法和实际进入的方法 |
| [MRO Loom](https://github.com/juglanshutao-sudo/codex-random/blob/436ec0b8cd312866dffca63d97bc39883b2d591d/mro-loom--228c491e5f--p13/README.md) | Writer 选择 Audit 后，另一个列表的 Compress 仍阻挡 Store。输出可回查 C3 的受阻表头 | 逐维展示距离与不相容类型，使读者能够从候选签名重算排序键 |
| [Thunk Ledger](https://github.com/juglanshutao-sudo/codex-random/blob/436ec0b8cd312866dffca63d97bc39883b2d591d/thunk-ledger--fd6--p11/README.md) | diamond 两种求值策略都得 44，而共享叶的求值次数不同。discarded argument 可直接显示未触发的计算 | 同样用事件区分可调用与已调用；保存完整声明使截断与错误路径可以重新执行 |

同日阅读 Common Lisp HyperSpec §7.6.6.1.2，核对按实参优先序依次比较特化类型。单继承与全类特化使本模型可用祖先距离逐位表达这一比较。[Sorting the Applicable Methods by Precedence Order](https://www.lispworks.com/documentation/HyperSpec/Body/07_ffab.htm)

§7.6.6.2 规定 around 可截断，before、after 方向相反，附加方法的值不进入主结果，而且没有适用主方法时报告错误。由此确定“截断时仍须有适用主方法”和“after 返回另一个值也不影响结果”两个验收例。[Standard Method Combination](https://www.lispworks.com/documentation/HyperSpec/Body/07_ffb.htm)

源码、中文事件和馆藏教学夹具均为本项目原创。外部资料仅用于核对语义、参照设计，未复制其中的源码和数据。唯一运行时依赖为 Python 及其标准库，由 Python Software Foundation License 等 Python 发行版所附许可覆盖。[Python 许可](https://docs.python.org/3/license.html)

V3 于 2026-12-03 取 Debian trixie 的 amd64 SBCL 发行包，运行版本为 SBCL 2.5.2.debian，下载文件 SHA-256 为 `c4153abbe1def77e5e2bd62d2f25295d60df80333ea1a13c44b53209d179ef67`。作者分别写出测试用 defgeneric/defmethod 声明和模型 JSON，用本机真实执行代替仅凭文档手算的参照。仓库只提交原创 Lisp 夹具和程序输出。SBCL 仅在选择实时交叉核验时使用。[Debian 发行包](https://deb.debian.org/debian/pool/main/s/sbcl/sbcl_2.5.2-1_amd64.deb) · [SBCL 项目及许可](https://www.sbcl.org/)
