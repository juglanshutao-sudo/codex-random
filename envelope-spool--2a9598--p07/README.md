# Envelope Spool · 信封卷宗

> V3 交付记录 · [独立复验与冻结源码](../_lab/batches/20261202-2a9598eba2c8/acceptance/P07.md) · [批次展页](../_lab/batches/20261202-2a9598eba2c8/index.html)

把一份静止的 **mboxrd** 邮件卷拆成能单独打开的 EML。档案员可查看邮件、核对每封所占的原始字节范围，再从这些 EML 和清单重组原卷。输入和输出都留在本机。依赖 Python 3.9+ 标准库，交付测试环境是 Linux，输出文件系统须支持硬链接。

## 从样卷开始

在本目录运行。样卷含三封虚构的阅览室来信，其中一封夹带四字节的 MIME 附件。下列命令新建两个输出，若名称已存在请换名。

```sh
python spool.py split examples/reading-room.mbox reading-room
python spool.py inspect reading-room
python spool.py verify reading-room --against examples/reading-room.mbox
python spool.py pack reading-room restored.mbox
cmp examples/reading-room.mbox restored.mbox
```

`reading-room/000001.eml` 可用邮件软件或文本查看器打开。第一封正文开头是 `From the east cabinet:`，第二行开头是 `>From`，第三行是 `>>From`。第三封的最后一个句点之后没有换行。对副本做标注或另存，保存过的邮件可能改变头字段折行、换行或 MIME 边界。

[原始样卷](examples/reading-room.mbox) · [可独立打开的第一封信](evidence/reading-room/000001.eml) · [清单](evidence/reading-room/manifest.json) · [复装样卷](evidence/rebuilt.mbox)

## 如何读清单与结果

`inspect` 读取清单并列出文件、以 0 为起点的原卷偏移、含信封行的记录长度、移去引号的行数、载荷中的 CRLF/LF 行数和无终止符的尾行数。样卷三段范围分别是 [0, 270)、[270, 499)、[499, 676)。查看信息后，用 `verify` 读取 EML 本身核对内容。加上 `--against` 可独立哈希仍保存的原卷。

`manifest.json` 保存每封的序号、固定文件名、偏移、含终止符的信封行 Base64、消息和原记录各自的 SHA-256 与长度，以及全卷摘要。复装过程逐行对读出的 EML 回加引号，因此只存一份邮件载荷。清单内连续范围、消息清单、信封、计数和摘要都参与验证。若有人同时改写所有数据和摘要，须借助一份单独保存的可信原卷核实来源。

## 边界约定

- 输入是已完成写入的 mboxrd 快照。从字节零开始，物理行行首的 ASCII `From ` 开启一封新信。日期和发件人按原字节保存。零字节表示零封；相邻信封表示空载荷，末尾没有换行的信封也可表示空载荷。
- 每个 `^>+From ` 行去掉最左边一个 `>`。还原时对 `^>*From ` 行补回一个。大小写和 `From` 后的空格必须匹配。裸 CR 属于当前物理行的数据，LF 与 CRLF 可混用。
- 两条信封之间的所有尾部空行均保留在前一封 EML 里。具体写入端可能额外插入一空行，这在字节上和邮件本身的尾空行相同。复装保留完整原样。
- mboxo、mboxcl 和 mboxcl2 的正文解释不同；`Content-Length` 不参与分界。未转义的正文 `From ` 与信封字节相同，工具会将其视为下一条消息。归档前需从上游确认格式。在该边界内保留 MIME、NUL 和非 UTF-8 原字节，输入邮件本身的可解析程度取决于上游。
- 载荷按物理行流式读取，内存取决于最长一行与消息索引长度。磁盘应容纳拆出的载荷或复装出的新卷。

## 出错后怎么办

工具返回 0 表示成功，内容或 I/O 错误返回 1。诊断写入标准错误。遇到 EML 修改会报告文件名及原卷偏移；缺项报文件名，意外添加的 EML 也会报出。已存在的目标受到保护。复装全部校验通过才发布目标文件。

先用 `audit` 一次列出所有缺失、修改和意外出现的 EML。报告给出每封的原卷半开字节区间，并独立标明作为恢复来源的原卷是否通过校验。可加 `--json` 保存结构化调查记录。有异常时退出码为 1，审计结果仍然会写到标准输出。清单本身无法解析时，会先给出标准错误诊断。

```sh
python spool.py audit reading-room --against examples/reading-room.mbox
python spool.py recover reading-room examples/reading-room.mbox second-recovered.eml --message 2
python spool.py recover reading-room examples/reading-room.mbox last-recovered.eml --offset 675
```

`--message` 从 1 起算。`--offset` 从 0 起算，可指定信封行或载荷中的任一字节。两个例子分别提取第二封和第三封。若第二区间内的 `000002.eml` 全部丢失，上述第一条恢复命令仍可工作。恢复只需要原清单与可信的静止原卷。提供单独记录的档案 SHA-256 时，可在命令末尾加入 `--source-sha256 <64位十六进制摘要>`。

恢复会逐块哈希整卷、核对所有信封起点，然后用偏移直接读出目标记录。它逐字节核对该信封，验证原记录和所写 EML 的长度与 SHA-256。读取期间还会比较同一个打开文件的大小以及元数据时间。输出必须是损坏目录以外的**新文件**，同名文件与符号链接均受到保护。输出的 EML 可交给读者或用于人工比对，原始损坏现场保留供调查。

如果整份清单也丢失，可以用可信原卷重新运行 `split`，选择另一个新目录，再执行 `verify --against`。

若程序遭遇不可捕获的中断，拆卷目录可能只有 EML 和临时清单。请另选新的未占用目录重试。已发布的清单放在拆卷末步；复装中断留下的隐藏临时文件可在排查后单独清理。

## 复现与设计依据

```sh
python v0.py
python -B test_spool.py -v
python -B examples/recovery_demo.py
```

V0 独立检查混合行尾、多级引号、二进制字节和缺尾换行的七行样本。V1 以实际 CLI 完成 10 个测试，包含 28 封、924 个载荷行的固定种子独立期望值、标准库邮件解析器读取 MIME 附件、原卷逐字节核对及错误恢复。[实测清单](evidence/inventory.txt) · [V0 结果](evidence/v0.txt) · [V1 测试](evidence/v1-tests.txt) · [三份参照和差距](docs/references.md)

256 封恢复演示在临时目录中生成样卷，制造一处修改、一封缺失和一份额外 EML。运行可看到同一封按序号和偏移分别取出的 SHA-256，以及错误原卷和已有目标被拒绝的结果。V3 的 19 项测试还覆盖只有清单的归档、跨读取块的信封行、错误索引和受损摘要。[分阶段记录](docs/iterations.md) · [实际恢复结果](evidence/recovery-256.txt) · [V3 测试](evidence/v3-tests.txt)
