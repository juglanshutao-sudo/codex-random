# 分袋到件簿

分批移交档案时，先到的可能是标有 `2 of ?` 的第二袋。接收员验证解包后的目录，签收每次到件，再用同一台账查询尚缺的序号与矛盾声明。软件保存校验结果和收据；档案内容由原有存储流程保管。

## 从两个样袋开始

Linux / POSIX、Python 3.10+，仅需标准库。从本项目目录运行：

```sh
python -B demo.py
python -B -m unittest -v
```

演示在临时目录中启动六次独立进程。第二袋先到，输出缺号区间 `[[1,1]]`、尾部未知；重送第二袋仍只有一个已收序号；一份损坏的第一袋校验失败；收到完好的第一袋后齐件。随后同一序号的外部标识改变，产生须人工核对的收据。完整实例输出见 [demo-result.json](evidence/demo-result.json)。

对自己的台账，传入稳定的发送方代号与外部存储路径。以样本移交为例：

```sh
python -B accession.py --ledger ./field.sqlite --sender field-office receive samples/field-notes-02
python -B accession.py --ledger ./field.sqlite --sender field-office receive samples/field-notes-01
python -B accession.py --ledger ./field.sqlite --sender field-office status FIELD-84
python -B accession.py --ledger ./field.sqlite --sender field-office history FIELD-84
```

## 怎样读收据

|字段或状态|解释与下一步|
|---|---|
|`accepted` / `retransmission`|首次占用序号 / 同一序号的负载指纹一致。每次验证都有独立编号和 UTC 时间。|
|`unknown_total`|总数尚未确定。missing_ranges 列出直到最高已收序号的缺号，unknown_tail 表示之后仍可能有袋。|
|`incomplete` / `complete`|已知总数，仍有缺口 / 每一序号已签收。这里只说明袋到齐，档案内容的业务审查另行进行。|
|`needs_review`|有校验通过但声明互相矛盾的包。查 history 中 conflict 的 reason、两袋指纹及外部标识，联系交存方。原始签收内容得到保留。|
|`missing_ranges`|闭区间 [起,止]，按实际已收序号计算，即使总数极大也是紧凑结果。|

`receive` 成功输出 JSON 并退出 0；有效但矛盾的到件会持久化冲突收据并退出 3；无效输入或数据库错误输出 JSON 到 stderr 并退出 2。status/history 查询成功退出 0，以 state 判断齐件。第一次校验失败不创建台账。并发写者使用 SQLite 事务互斥，验证在事务开始前完成，读取用只读连接。

## 接收约定

- 仅处理已安全解包、接收方控制且校验期间静止的目录。使用普通文件与目录；所有组件以禁止跟随符号链接的方式打开，拒绝管道、设备、未取回文件清单和穿越路径。台账放在包外的本地可靠磁盘。
- 支持 BagIt 1.0、UTF-8、SHA-256 与 SHA-512。每份负载清单必须完整且无重复；所有所列值逐字节计算。可选标签清单须覆盖负载清单并校验所列标签，可选 Payload-Oxum 同步核实。未知算法拒收。工具没有替代特定机构的 Profile 校验、授权或签名鉴定。
- 身份键是接收方指定的 sender + Bag-Group-Identifier + Bag-Count 的序号。组号区分大小写。External-Identifier 可空，也允许不同序号共享；同一序号出现两个不同的非空值会留置。缺失的外部标识可以由相同负载的重传补齐。
- 收据的 fingerprint 按 UTF-8 相对路径排序，SHA-256 输入为版本前缀以及每条路径的 8 字节大端长度、路径字节、文件 SHA-256 原始摘要。因此改名或内容变化会触发矛盾，打包目录名、清单排列和更换校验算法不影响重传判定。标签变化受外部标识和声明总数规则检查。
- 已接受的任何序号、总数、外部标识不会被矛盾请求覆盖。当前版本把冲突持续保留待核；源目录应另行留存以便复核。内存占用随清单、文件路径和本组收据数增长。校验时读取清单全文，负载以 1 MiB 块流式读取。

[需求与同类工具](REFERENCES.md) · [迭代记录](ITERATIONS.md) · [V0 数据与假设](evidence/V0.md)。样袋为虚构田野笔记移交，自编 CSV 与文本可直接检查。
