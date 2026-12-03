# 分信规则试排 · 工作流终审

**通过。** 冻结版本 `3ed29165`，独立复验于 2026-12-03 UTC，Python 3.12.14。比对基线后在临时副本运行，原来创建的两封反例邮件另存于首轮工作目录。

## 首轮投递差异

直接重放首轮文件。旧脚本只有 keep，新脚本第 2 行按 `:is` 比较 Subject 与 Print，分别使用明文两端空格以及 `=?UTF-8?Q?_Print_?=`。本次输出 `2/2 changed`，两封都在新脚本第 2 行命中并送至 Print，旧去向都是 INBOX。首轮漏掉 MIME 编码邮件的问题关闭。

## 逐封解释与交叉核对

```sh
python -B rehearse.py examples/before.sieve examples/after.sieve examples/mail --json
python -B rehearse.py examples/before.sieve examples/after.sieve examples/mail --explain 02-repeated.eml
python -B rehearse.py examples/before.sieve examples/after.sieve examples/mail --explain 07-cpython.eml --json
python -B experiments/crosscheck.py
python -B -m unittest -q
```

完整目录只改变 01-folded、02-repeated，共 2/7。第二封单独查询时分母变为 1，印务规则依次检查第 6、7 行 X-Team，仅第二次命中；新动作从 Weekly 变为 Print。上游 CPython 邮件的分母也是 1，两个规则都在脚本第 10 行命中邮件第 3–4 行的 Received，仍进入 Receipts；缺少的 X-Team 与存在但未命中的 Subject 可分辨。另以原始 `.eml` 字节按物理行拆分，确认 JSON 所指字段首行以对应字段名起始，第 4 行确为折行延续。查询不存在的确切文件名时返回 2，stdout 为空。未支持的比较器仍在规则第 2 行第 11 列明确报错。

60 封 MIME 交叉样本有 12 封精确匹配、12 封只匹配 ASCII 折叠、36 封进 INBOX；与预置去向差异为 0，显式 keep 对照下 24 封改变。17 项项目测试通过。无未闭的首轮事项。核验范围是 README 中本地解释器支持的语法及头部处理，未连接邮件服务器。
