# Statement Relay · 对账单接力

将不同日期下载的 OFX 银行对账单放进同一本地档案，查出每个账户当前有效的交易。重复下载不会增加收入。银行替换过一笔交易时，CSV 只列更正链末端的有效金额；原始文件、旧金额、删除指令和每一次出现的位置可从 JSON 查回。

**适用场景**　记账人员准备将重叠月份的数据交给下游分析，需要分辨重复下载、银行主动更正和标识碰撞。GnuCash 维护者曾在用户邮件列表确认，部分银行跨文件复用 FITID，导致自动去重遗漏真实分录。本工具将这些争议列出供核对。[GnuCash 用户案例](https://lists.gnucash.org/pipermail/gnucash-user/2024-February/110880.html)

## 五分钟跑通

需要 Python 3.9+（验证环境为 3.12）及其标准库 SQLite。从本项目目录运行。以下示例建议使用新的数据库文件。

```sh
python3 relay.py --db demo.sqlite import examples/03-final.ofx
python3 relay.py --db demo.sqlite report
python3 relay.py --db demo.sqlite import examples/01-open.ofx examples/02-overlap.ofx
python3 relay.py --db demo.sqlite report
python3 relay.py --db demo.sqlite report --format csv > entries.csv
python3 relay.py --db demo.sqlite report --format json > audit.json
```

首次导入只有后续更正，缺少目标 C-7。补齐前两份文件后，账户 0001 从咖啡扣款 −4.25 → −3.95 → −3.75，手续费 F-2 被 F-3 删除，工资 +1000.10 只计一次。该账户的已确认净发生额为 USD 996.35。0002 单独保留同号 C-7 的 EUR 20.20。再导入相同文件，档案与报告保持一致。

```sh
python3 relay.py --db demo.sqlite import examples/04-review.ofx
python3 relay.py --db demo.sqlite report --require-clean
python3 relay.py --db demo.sqlite report --format json > audit.json
```

第四份文件提出三种待查事项：工资 P-9 金额冲突、停车费 A 同时被两条指令更正、退款 X-1 指向缺失记录。此时严格模式仍输出报告，同时返回 3。仅两个独立且证据完整的分录进入 CSV。JSON 的 `events[].variants[].origins[]` 给出文件 SHA-256、对账单序号与行序号（均从 1 开始）。用摘要提取原件：

```sh
python3 relay.py --db demo.sqlite source SHA256_FROM_AUDIT > original.ofx
```

## 查询一笔交易的来龙去脉

```sh
python3 relay.py --db demo.sqlite trace C-7
python3 relay.py --db demo.sqlite trace C-8 --acctid 0001 --format json
python3 relay.py --db demo.sqlite trace P-9
python3 relay.py --db demo.sqlite trace MISSING
```

以 C-7 查询会分别列出 USD 和 EUR 账户。在 0001 的更正链中，原扣款 −4.25、第一次更正 +0.30、第二次更正 +0.20，最终有效金额为 −3.75。每一步的 change 表示对该笔净额的调整，contribution 表示调整后该笔在账本中的金额。DELETE 将贡献清零。trace 按更正引用顺序排列有效链，下载日期和文件名顺序不会改变结果。[逐步计算与来源实录](evidence/trace-clean.txt)

P-9 的两个工资版本都会列出，different_fields 标出 TRNAMT，三个来源位置可逐个回看。缺失的 MISSING 没有自己的观察记录，相关 X-1 仍提供其更正所指的 ID。待查链不计算每步净额。支持 `--bankid`、`--branchid`、`--acctid`、`--accttype` 的精确文本筛选；查询空分支用 `--branchid ''`。无匹配时返回 2。[两个金额的核对实录](evidence/trace-conflict.txt)

## 输入与判定

- 支持 UTF-8 XML 银行入账报表子集：OFXHEADER 200、VERSION 201 或 220、SECURITY NONE；一个或多个成功的 BANKMSGSRSV1/STMTTRNRS。账户键由 BANKID、可选 BRANCHID、ACCTID、ACCTTYPE 组成，保留前导零。账户的 ACCTKEY 是校验字段。数据库保存原件，含账户资料，应按原始对账单管理。
- 每笔分录必须有 TRNTYPE、DTPOSTED、TRNAMT、FITID。支持常用文本、日期与引用字段，完整清单见 [ofx_reader.py](ofx_reader.py)。货币采用报表 CURDEF。遇到外汇子结构、PAYEE 聚合、未知交易字段、非银行报文、旧 SGML 和异常状态时整批拒绝并返回 2。读取器验证本工具处理的字段；完整 DTD 检验是样本的额外验证步骤。
- 数值以最多 32 字符的无指数十进制读入。金额末尾的零与正号没有身份意义，导出可省略。日期接受 YYYYMMDD 或带完整时分秒、可选毫秒和时区的文本，保留原始表示。文本去首尾空白；可选字段存在性及内容参与版本比较。语义等价但日期拼写不同的记录也会进入审查。新 FITID 即使金额和日期相同，也代表独立身份。
- 相同账户/FITID 的规范化字段与币种一致时合并来源。CORRECTFITID 指向被更正的旧 FITID。唯一连通链的末端是 REPLACE 或普通交易时输出末端金额；DELETE 停止该链入账。
- 缺失目标、同 FITID 不同载荷、同目标多条更正、环、对 DELETE 的再次更正、同链币种改变，均整条关联链暂缓入账。暂缓策略由本工具制定。完整档案每次确定性重放，补导缺失文件可解除待查。不同账户间不跟随更正。
- 总计按账户和币种分别列示有效分录的**净发生额**。下载期间可重叠，也可能缺少月初项目；LEDGERBAL 另存为银行报告的余额。保留整数和小数位的精度，汇总不使用浮点数。解析与重放均在内存中处理，适合个人或小型账簿的本地文件集。

## 验证与证据

```sh
python3 -m unittest discover -s tests -v
python3 tools/audit_demo.py
python3 tools/make_examples.py
```

复现实验含 6 种导入顺序、断链补齐、原件重放、事务回滚和十进制边界。独立验算程序只调用 CLI，从源 XML 逐条重读并与 JSON 的全部观察位置及值对照，再用人工真值检验 CSV 和净发生额。公开规范 §11.14.1 的两笔示例事实独立重建为 [参考报表](examples/reference/section-11-14-1.ofx)，结果为 USD −500.00，规范样例的银行余额是 200.29。

[设计、参照与版本记录](docs/development.md) · [V3 测试结果](evidence/tests-v3.txt) · [逐条独立验算](evidence/audit-v1.txt) · [DTD 验证](evidence/dtd-v1.txt) · [MIT 许可](LICENSE)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
