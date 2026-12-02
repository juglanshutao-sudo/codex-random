# 家谱证据链

两人的 GEDCOM 记录隔了几步？哪一份家庭记录、哪几行原文支持每一步？这里的离线工具从研究者已有的家谱导出文件回答这两个问题。无需服务或第三方包。负责人为 P08，项目号为 20261201-2791e7e3-P08。

## 从港城家谱样例开始

用 Python 3.10 或更新版本在本目录运行。实测解释器版本见 [环境记录](evidence/environment.txt)。

```sh
python3 kinship.py people examples/harbor.ged
python3 kinship.py audit examples/harbor.ged
python3 kinship.py path examples/harbor.ged LIN JO
python3 kinship.py path examples/mixed.ged C U --json > trail.json
```

自建虚构家谱中，Lin 和 Jo 的两次婚姻分别记录在 @HARBOR@ 和 @QUAY@。程序找到两条长度为 1 的家庭伴侣路径，对应互指行分别为 6、12、28、29 和 8、11、21、22。同一份文件还能验证 Tan 至 Lin 的亲子边与空指针。[离线样本](examples/harbor.ged) · [运行输出](evidence/harbor.txt)

在自建样本中，C 属于两个家庭。由 C 查 U 可读到收养事件中指定的 WIFE、收养记录名称和页码 42。由 C 查 T，家长类型为 UNSPECIFIED。SIB 至 C 可经 P 或 Q，均为两步。传入 `--limit 1` 可只展开第一条，输出仍含最短路径总数。路径按家庭和参与人 ID 确定性构造。ID 区分大小写，支持 `I1` 和 `@I1@`。

## 如何复核

1. 核对结果头部的文件路径及 SHA-256，确保行号适用于手里的原文件。
2. 每条边同时查阅 FAM 端 HUSB/WIFE/CHIL 和 INDI 端 FAMS/FAMC 的原始行。伴侣边只表示记录在同一家庭的伴侣角色，合法婚姻、时间和生物学关系需另查史料。
3. 亲子边列出 FAMC 下的 PEDI、STAT 和该家庭的收养事件。PEDI 作用于所指家庭；收养事件的 ADOP 子项可进一步限定家长。缺少类型显示 UNSPECIFIED。矛盾 PEDI 并列展示并出诊断。STAT DISPROVEN 阻止该家庭成员关系成边。
4. 查看引文内的 evidence，可逐行还原收养事件、对应家庭及家长角色、所引记录、页码和题名。错类、失效引文分别报 citation_wrong_type 或 citation_unresolved，匹配的亲子关系仍可查询。[完整实例](evidence/v3-adoption.txt)
5. 事件引文按收养事件、所指家庭和被点名家长匹配。家庭成员指针行属于 GEDCOM 内部出处。引文的题名和 PAGE 属于原文件提供的史料线索，真实性仍需研究者核对。项目不会将个人级一般资料引用套到所有亲子关系上。
6. 查看 `audit` 或路径附带的诊断。单向记录保留在诊断中，补全互指后重新查询。父母子女有向环会给出一条返回已有祖先的见证路径；保留原始冲突边可供复查。

## 文件和行为

| 入口 | 结果 |
| --- | --- |
| `people FILE` | 人物 ID 与首个姓名，缺名时显示 ID |
| `audit FILE` | 人数、家庭数、可互证边数，以及带行号的诊断 |
| `path FILE START END [--limit N]` | 双向可走的最短关系链、确切条数、截断状态、原文行和适用的事件引文 |
| 各命令附加 `--json` | UTF-8 JSON，适合保存及后续对照 |

UTF-8 和 UTF-8 BOM 均可读取。以 CR、LF 或 CRLF 计物理行，文本内 U+2028 可保留。匿名 INDI/FAM 计入审计总数，另按物理行列出；可查询路径使用有 ID 的记录。解析器面向 GEDCOM 7 及采用兼容家庭指针语法的旧文件。它检查层级跳跃、重复 ID、无效或错类的指向和反向缺失；@VOID@ 按显式空指针处理。未知附加标签可以保留在解析树内。仅检验本工具涉及的记录子集。未实现 GEDZIP、ANSEL、指针外的关联、研究者自定义亲缘标签、通用史料文本拼接或全规范的基数验证。

退出码 0 表示查询已执行，含查无路径或发现诊断。退出码 2 表示文件、编码、格式或参数错误。自己至自己是唯一的零步路径。输出上限只控制展开数量，默认 20。高度互连的家系和大量异常诊断会增加内存与输出开销。

## 设计、验收与复现

最短路径采用无权广度优先搜索，为每个人保留全部最短前驱边，以动态计数计算总数，按需迭代回溯形成输出。两条边即使端点相同，只要家庭记录不同就保持独立。方向区分至家长、至子女、至家庭伴侣。当前模型展示可核查的记录链，研究者可依据每一步决定如何解释整条路径。[设计取舍](RESEARCH.md)

```sh
python3 experiments/probe.py
python3 -B -m unittest discover -s tests -v
sh verify.sh
```

`verify.sh` 运行全部测试、对真实文件重新生成结果，并与保存的验收输出作逐字节对比。所有输入均在仓库内。实现位于 kinship.py，CLI 回归位于 tests/，V0 原型位于 experiments/，公开与自建样本分别位于 examples/upstream/ 与 examples/，原始运行见 evidence/。[迭代记录](ITERATIONS.md)

### 可选官方样本复核

曾在 FamilySearch 官方发布的复婚和亲子样例上逐行核对路径，并保留了独立评审记录。以下命令从固定提交获取两份原件，在临时目录中验证 SHA-256、经由 CLI 产出的路径和每行证据，退出后清理临时副本。需要网络；默认离线验收无需此步。已自行取得两份原件时，可附加 `--local /path/to/samples`。[固定来源与授权核查](examples/SOURCES.md) · [官方样本核验输出](evidence/optional-official.txt) · [独立评审](reviews/review-p01.md)

```sh
python3 tools/check_familysearch.py
```

[独立审查、冻结源码与最终复验](reviews/README.md)
