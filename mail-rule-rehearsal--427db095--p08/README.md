# 分信规则试排

改动收信规则后，哪些存档邮件会进另一个文件夹？把新旧 Sieve 脚本和同一批导出的邮件交给试排器，它会逐封列出两次走过的条件、最终动作及改变去向的文件。整个过程只读取本地文件，邮箱和服务器无需接入。

## 重放一次调整

在本项目目录运行，使用 Python 3.10 或更高版本，无第三方依赖。实测 Python 3.12.14。

```sh
python -B rehearse.py examples/before.sieve examples/after.sieve examples/mail
python -B rehearse.py examples/before.sieve examples/after.sieve examples/mail --json
python -B -m unittest -v
```

印务组通常将周报投递到 Weekly，其他印务稿件进 Print。新版要求所有印务稿件都进 Print。样本中有两封同时满足这两个条件。01-folded 的主题跨行，02-repeated 的第二条 X-Team 才命中。结果应为 2/7 改变，两封均从 Weekly 改投 Print。03-weekly 的命中行从 3 变为 5，但文件夹相同。05-hold 经第 8 行显式 keep 和第 9 行 stop 进入 INBOX。06-body 没有相符的顶层邮件头，末尾触发隐式 keep。07-cpython 是上游开放测试语料中的原始文件，队列编号位于折行的 Received 中，去向为 Receipts。

终端逐封显示实际求值的分支行及动作行。JSON 的 messages[].old 和 new 还会记录首个匹配证据的字段名、该字段第几次出现（从 1 起）及规则中的键。changed 只比较最终文件夹集合，同一脚本重复投向相同文件夹会在动作轨迹中保留每一次请求。模拟器假设默认邮箱为 INBOX，INBOX 大小写等价，其他邮箱名区分大小写。

## 查一封信为什么这样分

```sh
python -B rehearse.py examples/before.sieve examples/after.sieve examples/mail --explain 02-repeated.eml
python -B rehearse.py examples/before.sieve examples/after.sieve examples/mail --explain 07-cpython.eml --json
```

按目录内的确切文件名选择一封，汇总的分母也变为 1。每条规则列出匹配方法、比较器、字段名、键和实际检查的字段。第一例的新规则在邮件第 6 行读到第一条 X-Team，未匹配；第 7 行的第二条匹配 print，最终进入 Print。第二例的 X-Team 和 X-Desk 在信中缺失，Subject 存在但未命中，两版均在邮件第 3–4 行的折行 Received 上匹配。输出中的 rule@ 是脚本行号，mail@ 是邮件原始物理行号，均从 1 开始。[第二次出现的字段](evidence/v3-repeat.txt) · [上游邮件折行定位](evidence/v3-cpython.txt)

## 编码标题回归

```sh
python -B rehearse.py examples/encoding/before.sieve examples/encoding/after.sieve examples/encoding/mail
python -B experiments/crosscheck.py
```

编码标题和明文标题都表示两端带空格的 Print，两封均应从 INBOX 改至 Print，命中新规则第 2 行。交叉验证先指定正文无关的主题和预期文件夹，再将主题按 UTF-8 或 ISO-8859-1 转为 Q 或 Base64 传输形式，变化边缘空白与内部字符。60 封邮件中 12 封精确命中，12 封仅 ASCII 折叠后命中，36 封回到 INBOX，结果全部符合预设。[编码回归](evidence/v2-after.txt) · [交叉验证结果](evidence/v3-mime-crosscheck.txt) · [当前测试](evidence/v3-tests.txt)

## 接入自己的规则和邮件

将目录参数替换为包含顶层 .eml 的目录即可，文件按名称排序。脚本按 UTF-8 读取，两份都先完成解析。正常（含有改变的邮件）返回 0，空目录、读入失败、脚本或邮件头无效时返回 2，标准错误流给出原因。比较完整后才输出报告。输出到标准输出，可自行重定向到新文件。

```sh
python -B rehearse.py examples/before.sieve examples/unsupported.sieve examples/mail
```

该负例在新版第 2 行第 11 列报告未支持的比较器。完整实现有三个文件，rehearse.py 负责目录、两版配对和报告，sieve_rules.py 负责带位置的语法树，mailroute.py 负责邮件头及执行。

## 支持的语义

- 条件支持 if、零或多个 elsif 和可选的 else，可嵌套 64 层。测试为 header、单个头名与键或各自的非空字符串列表。匹配为 :is（默认）或 :contains。所有同名字段、头名和键做任一匹配，匹配发生后结束该条件链。# 行注释与 /* 块注释 */ 及单行双引号字符串可用。
- 比较器默认为 i;ascii-casemap，只折叠 ASCII A–Z。显式 i;octet 保留大小写。保留折行延续行原有空格或制表符，比较前去掉字段两端空白。支持标准库可识别的 MIME encoded-word，转换失败时按原值比较。缺失字段始终为假，空字段可命中空键。只读顶层邮件头，支持 CRLF 和 LF，每封邮件的头部上限 1 MiB。
- fileinto 须先在脚本顶部 require "fileinto"。keep 可与 fileinto 共存。stop 从所有嵌套层退出，仍保留此前的投递。若没有显式投递便补入隐式 keep。
- 此实现覆盖上述明确列出的子集。服务器专属扩展、投递或转发调用、地址拆分、通配符、text: 多行字面量与实际邮箱名称有效性均在范围之外。未知语法（包括无法触达的分支）会报错。

## 验收与研究

[实际对比输出](evidence/v1-demo.txt) · [包含命中证据的 JSON](evidence/v1-demo.json) · [初版边界测试](evidence/v1-tests.txt) · [错误定位](evidence/v1-error.txt) · [需求、参照与来源许可](REFERENCES.md) · [版本记录](HISTORY.md) · [立项判据](experiments/protocol.md)
