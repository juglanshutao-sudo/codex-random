# V1 独立产品评审 · 借来的名字

评审者为 `/root/arts_topics`，项目负责人负责修订。评审于 2026-12-03 UTC 完成，环境为 Debian 13 x86_64、CPython 3.12.14。冻结提交为 `133fabcaeb2074fb1fc7baf899a19e8770226f30`。从仓库根目录将 `git archive 133fabcaeb2074fb1fc7baf899a19e8770226f30:borrowed-atoms--f706594b80d9--p13` 的结果解到全新临时目录，在导出的目录执行以下命令。作者工作树没有参与运行。

## 正常使用与语义反例

以一名检查课堂绑定规则的读者身份，从 `python3 -B atoms.py solve examples/rebind.nom --trace` 查看换名产生的守卫，再走地项核查和证书回放。新编题另给两个相交的交换和一个新鲜性条件。

```text
[a](b c)*X = [b](a c)*Y
c # Y
```

保存为 `review.nom`。执行 `python3 -B atoms.py solve review.nom --json > review.json`，得到 `X := (a b)*Y`、`c # Y`。将输出 witness 的两行写作 `X := ...` 与 `Y := ...` 后用 `atoms.py check review.nom check.env` 成功，`atoms.py replay review.nom review.json` 成功。

独立判断地项使用原子名字直接逐次交换、在作用域栈上取最近绑定序号、检查自由原子 c 这三步。在 X 与 Y 的有序笛卡尔积上逐组调用真实 `check` 命令，原子域为 `a,b,c,z,[a]a,[b]a,[z]b,pair(b,z),pair(a,c),[a][b]b,[a][b]a,pair([c]c,a)`。144 组中，手写解释器和 CLI 均接纳 8 组，其余 136 组均拒绝。另输入三行 `a # X`、`X = (a b)*Y`、`Y = b`，求解以码 1、`L1.recheck.recheck` 的 `b # b` 结束，失败证书可回放。

复跑 `python3 -B -m unittest -q` 通过 13 项；`python3 -B validate.py` 得到 27,018 次赋值、两端各 1,324 次接纳、0 次误接纳/误拒绝；去除残余守卫的对照多接纳 154 次。有限语料和通用完备性定理的边界在说明中写得清楚。Urban、Pitts 与 Gabbay 的原作确立捕获、置换和新鲜条件；αProlog 示例和 Levy–Villaret 论文分别给出实际编程例子与另一表示方法。独立运行证实了所列 CLI 工作流，外部使用量仍属于推断。[Nominal Unification](https://urbanchr.github.io/Unification/) · [αProlog 示例](https://raw.githubusercontent.com/aprolog-lang/aprolog/master/examples/simple/lam.apl) · [Levy 与 Villaret](https://arxiv.org/abs/1005.3731)

## BA-1 · P2 · 歧义证书被标记为 VERIFIED

状态为开放。将相反的状态字段放在现有字段之前。

```sh
python3 - <<'PY'
from pathlib import Path
s = Path('examples/rebind.certificate.json').read_text()
Path('dup.json').write_text(s.replace('{', '{"status":"unsatisfiable",', 1))
PY
python3 -B atoms.py replay examples/rebind.nom dup.json
```

实际以码 0 打印 `VERIFIED / Reconstructed 9 steps. All report fields match.`。收到这个文件的保留第一个同名字段的解析器会读到 unsatisfiable。重放读取时覆盖掉了第一项。验收要求在解析所有对象层级时检测重复字段，指明原因并以输入错误退出；保留原证书、调换键序但不重复的证书都应验证成功。应至少覆盖顶层 status 和 trace 内部的 rule。[RFC 8259 §4](https://www.rfc-editor.org/rfc/rfc8259#section-4)

## BA-2 · P3 · 超长 JSON 数值导致回放打印 Python 堆栈

状态为开放。如下输入在本版 Python 上命中 4,300 位整数转换上限。

```sh
python3 -c "from pathlib import Path; Path('giant.json').write_text('{\x22n\x22:'+'9'*5000+'}')"
python3 -B atoms.py replay examples/rebind.nom giant.json
```

实际退出 1，标准错误以 `ValueError: Exceeds the limit (4300 digits) for integer string conversion` 结束。1 已用于可解析证书的推导不匹配；README 将无法解析输入约定为 2。验收要求该输入不能产生内部堆栈，调用者能按文档区分读取/解析失败与推导相异。普通但不同的证书仍应返回 1。

V1 的求解与地项核查通过以上独立样本。证书入口的两项问题留给负责人修订后再做独立复验。
