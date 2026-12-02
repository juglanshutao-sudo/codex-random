# Envelope Spool · 信封卷宗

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
- V1 将两条信封之间的所有尾部空行保留在前一封 EML 里。具体写入端可能额外插入一空行，这在字节上和邮件本身的尾空行相同。复装保留完整原样。
- mboxo、mboxcl 和 mboxcl2 的正文解释不同；`Content-Length` 不参与分界。未转义的正文 `From ` 与信封字节相同，工具会将其视为下一条消息。归档前需从上游确认格式。在该边界内保留 MIME、NUL 和非 UTF-8 原字节，输入邮件本身的可解析程度取决于上游。
- 载荷按物理行流式读取，内存取决于最长一行与消息索引长度。磁盘应容纳拆出的载荷或复装出的新卷。

## 出错后怎么办

工具返回 0 表示成功，内容或 I/O 错误返回 1。诊断写入标准错误。遇到 EML 修改会报告文件名及原卷偏移；缺项报文件名，意外添加的 EML 也会报出。已存在的目标受到保护。复装全部校验通过才发布目标文件。

若 `000002.eml` 缺失或改动，从可信原卷拆入新目录，保留原目录供调查，核验新目录及输出。

```sh
python spool.py split examples/reading-room.mbox recovery
python spool.py verify recovery --against examples/reading-room.mbox
python spool.py pack recovery recovered.mbox
```

若程序遭遇不可捕获的中断，拆卷目录可能只有 EML 和临时清单。请另选新的未占用目录重试。已发布的清单放在拆卷末步；复装中断留下的隐藏临时文件可在排查后单独清理。

## 复现与设计依据

```sh
python v0.py
python -B test_spool.py -v
```

V0 独立检查混合行尾、多级引号、二进制字节和缺尾换行的七行样本。V1 以实际 CLI 完成 10 个测试，包含 28 封、924 个载荷行的固定种子独立期望值、标准库邮件解析器读取 MIME 附件、原卷逐字节核对及错误恢复。[实测清单](evidence/inventory.txt) · [V0 结果](evidence/v0.txt) · [V1 测试](evidence/v1-tests.txt) · [三份参照和差距](docs/references.md)
