# 独立工作流评审 · 分信规则试排

首轮基线 `343b7daa`，Python 3.12.14，项目路径与基线无差异。实阅 README、REFERENCES、`sieve_rules.py`、`mailroute.py`、`rehearse.py`、原有测试，以及 RFC 5228 的头部比较、解码与比较器说明。

独立副本执行 `python -B -m unittest -q`，12 项通过。执行 `python -B rehearse.py examples/before.sieve examples/after.sieve examples/mail` 返回 0，只有 01-folded、02-repeated 从 Weekly 转至 Print；05-hold 在第 8 行 keep、第 9 行 stop，06-body 走到末尾 implicit keep，07-cpython 命中 Receipts。核对了重复字段和差异清单。实际运行范围是本地 CLI。

## 编码后的头部边缘空白改变投递

```sh
d=$(mktemp -d)
mkdir "$d/mail"
printf '%s\n' 'keep;' > "$d/before.sieve"
printf '%s\n' 'require "fileinto";' 'if header :is "Subject" "Print" {fileinto "Print";}' > "$d/after.sieve"
printf '%s\r\n' 'Subject: =?UTF-8?Q?_Print_?=' '' > "$d/mail/encoded.eml"
printf '%s\r\n' 'Subject:  Print ' '' > "$d/mail/plain.eml"
python -B rehearse.py "$d/before.sieve" "$d/after.sieve" "$d/mail"
```

两封信的已解码 Subject 都仅在 Print 两端带空格。实际 `1/2 changed`：plain.eml 投至 Print，encoded.eml 新脚本的 if@2 miss，仍去 INBOX。`decode_value` 先在原始字节转成的文本上去两端空白，MIME 解码后的文本直接进入匹配。Sieve 的 header 值比较要忽略头尾空白，编码过的标题应与明文等价。验收为两封均列入 changed、命中第 2 行；保留字段内部空格、制表符和大小写比较器既有行为。[RFC 5228 §2.7.2](https://www.rfc-editor.org/rfc/rfc5228.html#section-2.7.2) · [RFC 5228 §5.7](https://www.rfc-editor.org/rfc/rfc5228.html#section-5.7)

首轮结论：主要投递对照可复现，MIME 字段解码后的边缘空白会漏报变化，待复验。
