# 假设审理室 · 稳定模型解释器

规则作者和逻辑编程学习者可以在这里检查有限命题程序的所有稳定模型，并核对某个候选为何成立。程序会列出被取消的规则、各轮首次推出的原子、所有在同轮支持该原子的规则，以及具体的失败见证。

## 运行

在项目目录执行以下命令，然后用现代浏览器打开终端地址的 `/index.html`。Python 3 仅用于提供本地静态文件，求解和保存都在浏览器中运行。无需安装前端依赖或连接外部服务。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

[交互页面](index.html) · [正环反例的桌面核查](evidence/v3-desktop-proof.png) · [手机核查第 64 个答案](evidence/v3-mobile-candidate.png)

1. 选择“货件分流”或粘贴程序，点击“计算答案”。每行一条事实、单头规则或约束，以句点结束。可用 `F1:` 标记规则，用 `%` 注释；无标签行按原始行号命名。
2. 点击一个稳定模型，或单独点选原子。查看与当前候选对应的归约、推导轮次与约束命中。编辑规则后需要重新计算。
3. 超过四个答案时，使用模型选择框查看完整列表。“核查候选”可从编辑区直达候选原子；在文本框上按 Tab 两次、Enter，再按 Tab 即可操作首个原子。
4. “保存会话”将规则和所选候选写入当前浏览器的本地存储。保持规则不变再次计算会保留所选候选。使用同一地址重新打开即可恢复。

### 例题：货件分流

这是为演示构造的规则。已登记的货件可默认放行或暂存；放行则进入发运，暂存和发运不能同时成立。两个答案是 `{hold, logged}` 和 `{dispatch, logged, release}`，所以每个答案都含 `logged`。点选第二个答案，再取消 `dispatch`，会看到候选漏选该原子，第 3 轮由 R4 推出。页面中示例自 F1 起；命令行示例首行是注释，因此文件中的 R4 位于第 5 行。[程序](examples/dispatch.lp) · [实际模型](evidence/dispatch-models.json) · [失败候选的完整 JSON](evidence/dispatch-replay.json)

### 命令行及独立核验

Node.js 18 或更新版本，无需 npm 安装。结果输出为 JSON。未知原子或语法错误写至 stderr 并返回状态码 2。用 `-` 从 stdin 读程序，空候选传空字符串。
 
```sh
node cli.js solve examples/dispatch.lp
node cli.js inspect examples/dispatch.lp 'release,logged'
node cli.js inspect examples/dispatch.lp ''
node verify.js
```

复查外部基准需要 Python 3、clingo 5.8.0。浏览器回归另需 Python Playwright 与 Chromium；系统未提供 Chromium 时，可用 Playwright 自带浏览器或指定 `CHROMIUM_PATH`。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install clingo==5.8.0 playwright
python oracle.py > /tmp/reduct-room-clingo.json
diff -u evidence/clingo.json /tmp/reduct-room-clingo.json
python evidence/v0.py
python -m playwright install chromium
python browser_check.py
```

要复查多答案边界与极小性解释，在上述 Python 环境中执行：

```sh
python oracle_many.py > /tmp/reduct-room-many.json
diff -u evidence/v3-clingo.json /tmp/reduct-room-many.json
python revision_browser.py v3
```

[64 答案示例程序](examples/six-pairs.lp) · [V3 浏览器实测](evidence/v3-browser.txt) · [极小性见证复核](evidence/v3-verify.txt) · [外部答案基准](evidence/clingo.json) · [最小性检验实测](evidence/verification.txt) · [浏览器操作实测](evidence/browser.txt)

## 输出与边界

单候选 JSON 的 `minimality.kind` 有三种值。若为 `not_model`，`violatedRules` 列出每条被候选违反的归约规则及其正前提。若为 `proper_submodel`，候选已满足归约，却存在更小的模型；`subset` 给出这个真子集，`removed` 是删除的原子。例如 `p :- p.` 的候选 {p} 满足规则，空集也满足，足以判定 {p} 不极小。若为 `least_model`，候选就是满足全部归约规则的最小模型。

程序保留不含候选中默认否定原子的规则，并移去其中的默认否定文字。从空集开始同步应用正向有头规则直到不再增长。稳定候选等于该闭包，且通过约束。检查失败时分别列出候选集与闭包触发的约束。候选中无支撑的原子旁列出能产生它的规则，附被哪项假设取消或缺少哪些正前提。

全枚举上限为 12 个不同原子，最多检查 4096 个候选。超过时返回 `status: "limit"`、`models: null`，单候选核查仍可用。全枚举完成后可能原子为并集，必然原子为交集。零模型返回 `status: "no_models"`、`models: []`，两项统计均为 null。空程序返回 `models: [[]]`，唯一答案为空集，两项统计均为空列表。

每份输入最多 160 条规则、32768 个字符。支持小写英文字母开头的命题原子、事实、合取、默认否定与无头约束。变量、函数项、显式否定、析取与聚合超出语法范围。模型列表顺序仅用于界面显示。

## 需求与参照

2026-12-02 直接打开讲义、上游 README 和 Guide，其内容及本地对照如下。课程和手册说明学习者需要检查候选的语义；把这项检查组织成一个双栏工具属于项目设计判断，未开展用户访谈。

| 参照 | 观察、借鉴 | 此工具的范围与差距 |
|---|---|---|
| [TU Dresden，ASP Syntax and Semantics](https://iccl.inf.tu-dresden.de/w/images/6/60/FLP2025-10.pdf) | PDF 第 22–24 页给出归约、最小闭包及正环反例；逐项复现 p、q 的四个候选。 | 可输入自定义程序并定位来源行；讲义还讲述含变量、地面化等更广语言。 |
| [Potassco clingo](https://github.com/potassco/clingo) | 阅读上游 README 并实际运行 5.8.0，使用全部答案作为外部真值。 | 解释每一步对候选的影响；clingo 的地面化、大规模求解与丰富语法超出本工具范围。 |
| [The Potassco Guide](https://potassco.org/guide/) | 查看 Quickstart、Language、Examples 与 Warnings 目录，参考示例与错误反馈的安排。网站标为 clingo 6 编写中的手册，本项目外部回归固定于 5.8.0。 | 支持逐候选阅览和输入错误行号，未覆盖 Guide 的综合建模或多阶段求解。 |

仓库近邻“推导窑”（20261201-c345d13252-P12）的项目索引列出正 Datalog 单一不动点与推导见证。本项目的结果取决于候选，处理非单调默认规则、多解和零解。

应用代码、界面、构造数据与截图均为本项目自制。讲义的短规则例仅作为教学事实重现，原文与图片未打包。外部软件按各自许可取得，clingo 上游标注 MIT。[开发记录](DEVELOPMENT.md) · [评审记录](REVIEW.md)
