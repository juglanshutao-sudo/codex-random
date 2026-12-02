# Contact Lineage · 联系人属性溯源

手机把同一来源从「1」改编为「3」，另一个客户端又改了邮箱。两份导出的 vCard 中，哪一行仍指向原来的属性？Contact Lineage 在本地比较两份 UTF-8 vCard 4 导出，输出字段值、文件行号、全局 PID 和身份冲突，供同步维护者复核。

## 跑一次比较

在本目录使用 Python 3.10+ 标准库。每份文件可以串联多个联系人。每张卡需要一个 UID；URI 类型按下文的比较规则归一，显式声明 VALUE=text 的 UID 按原值对应。

```sh
python lineage.py examples/rfc-left.vcf examples/rfc-right.vcf
python lineage.py examples/sync-left.vcf examples/sync-right.vcf --json > audit.json
python lineage.py examples/sync-left.vcf examples/collision.vcf --strict
python -B -m unittest -v
```

第一条报告同一个 EMAIL 发生修改。左侧 PID 为 4.2,5.1，右侧为 5.1,5.2，双方映射后共有的身份是本地属性号 5 和来源 UUID 3eef374e-7179-4196-a914-27358c3e6527。第二条产生一份带每侧原始 PID 和归一身份的 JSON。第三条列出共用同一身份的两条右侧邮箱并返回 1。[样例说明](examples/README.md) · [实测文本](evidence/sync.txt) · [RFC 样例 JSON](evidence/rfc.json)

| 报告状态 | 可据此判断什么 |
| --- | --- |
| unchanged / modified | 同一联系人、属性名称、共享来源 URI 与属性号，唯一对应。比较展开后的原始属性值、组和非 PID 参数。 |
| left-only / right-only | 该侧已知的全局属性身份仅在该侧出现。另一侧可能使用全新 PID 或缺少来源。 |
| unresolved | 缺少可用的全局身份，如缺 PID、本地 PID、来源未映射或映射冲突。 |
| ambiguous | 同一个关联分量在某一侧包含多个属性实例。报告同时显示全部相关行，避免任意挑选。 |

默认收集 EMAIL、TEL、ADR、IMPP、URL，另收集带 PID 的其他可重复属性，如 FN 或扩展项。未附 PID 的姓名、单值 N、REV 等无需进入联系方式列表。字段名、组名、TYPE 值和参数次序按相应规则比较。属性值保留文本写法，值转义或电话格式的不同会显示为修改。每侧都保留原始 PID，来源集合的差异可从 JSON 的 identities 读取。只按全局身份配对，邮件相同或电话相同本身不能证明身份连续。

普通模式在生成带诊断的报告后返回 0。严格模式遇到未解析来源、缺失 PID 或身份歧义时返回 1。文件读取失败、非 UTF-8、不支持的版本、重复 UID 和无法解析的内容行返回 2，并将原因写到标准错误。需要落盘时使用 shell 重定向。

## 解析与判定

读取器先按字节展开折行，再解码 UTF-8，因此能处理跨 UTF-8 字节的折行。它将整张卡的 CLIENTPIDMAP 收齐后解析每个 PID，支持多个 PID 参数和逗号列表。以「属性名、本地号、来源 URI」为索引，把两侧同身份属性连成分量。卡之间、不同性质的属性之间各自独立。歧义分量不会被拆成多个可确定配对。映射含混会被隔离至相关属性；多来源 PID 仍能用双方唯一共享的有效来源归属，并保留其余诊断。

URI 比较处理方案名和主机大小写、无保留字符的百分号编码、绝对路径点段、HTTP(S) 默认端口和空路径、UUID URN 的十六进制大小写。保留百分号编码的保留字符、非 UUID 的 URN 名称特定部分、空查询和片段分隔符。这里比较的是 URI 语法与指定方案等价规则，不访问任何服务器。RFC 3986 提供多层等价规则；其他方案特有的别名可能仍显示为各侧单独身份。[RFC 3986 §6](https://datatracker.ietf.org/doc/html/rfc3986#section-6) · [UUID URN](https://datatracker.ietf.org/doc/html/rfc9562#section-4)

## 使用依据与对标

- DAVx⁵ 的技术说明给出同一联系人在本地和服务器同时被编辑时的冲突流程，手册还说明如何由 Android 联系人映射到 vCard。这里提供离线快照核查，帮助维护者解释具体的属性差异。公开资料表明这一工作流确实存在；本项目没有采集真实用户通讯录或测量市场规模。[DAVx⁵ 技术说明](https://manual.davx5.com/technical_information.html)
- RFC 6350 §7.1–7.2 的同步例子提供身份匹配准绳。它的可选智能合并需要实现自行选择，本项目对缺乏全局身份的实例保留未决状态。[RFC 6350 同步](https://datatracker.ietf.org/doc/html/rfc6350#section-7)
- sabre/vobject 逐实例读取重复的 ADR、EMAIL、TEL，并处理属性组；它的转换测试提供了一个真实实现的兼容性边界。这里重点实现两份快照的来源解释。[sabre/vobject 文档](https://sabre.io/vobject/vcard/) · [上游测试](https://github.com/sabre-io/vobject/blob/master/tests/VObject/VCardConverterTest.php)
- CardDAV 定义地址簿资源、UID 约束和 vCard 数据类型转换。地址簿导出可能包含多张卡，工具在 UID 范围内比较。CardDAV 服务连接及写回超出本地审计功能。[RFC 6352 §5](https://datatracker.ietf.org/doc/html/rfc6352#section-5)

## 验收与阶段

负责人 P09，批次 20261202-ef739a，目录 contact-lineage--ef739a--p09。关键不确定性是来源数字重用导致错联。V0 的最小探针在 RFC 形状的数据上检测来源改编与数字碰撞，成功条件为只恢复一个应有的共享身份。[探针](probe.py) · [实测](evidence/v0.txt)

V1 的验收覆盖完整 CLI、两份输入与结构化报告、标准示例、错联和歧义、非法输入、折行和跨卡隔离。自动测试和冻结源码指纹随项目保存。数据集以公布的标准案例、公开实现测试和人工构造的边界为限。[测试](test_lineage.py) · [验证结果](evidence/tests-v1.txt) · [版本指纹](evidence/v1.sha256)

### 顺着行号核对冲突

V2 依照 RFC 6350 §5.5 单独处理 PID 的无引号数字语法。带引号的 PID 留在原始记录中并产生 invalid-pid；它不会让两侧误配。常规 TYPE 参数仍可按语法使用引号。[复现](evidence/v2-review-cases.txt) · [最初的独立发现](../_lab/batches/20261202-ef739a/reviews/P09/p16.md)

V3 在每个事件里提供 identity_witnesses，列明每一对来源和属性号直接连接的左右文件行。遇到一条旧属性带有两个来源而两条新属性各认其中之一时，维护者可以看到两条直接依据，继而判断分量为何含混。文本报告按联系人分组后输出这些行号，避免为地址簿的每张卡再扫描全部事件。验证覆盖折行、来源重新编号及一对多的直接见证。[冲突样本](evidence/collision-witnesses.json) · [14 项回归](evidence/v3-tests.txt)
