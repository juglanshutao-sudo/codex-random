# 家谱分送本 · Kin Parcel

给使用其他家谱软件的亲属准备一份 GEDCOM 7.0 文件。保管者先预览姓名和代数，再将公开支系另存；原编号、排除名单和哈希写进单独的本地审计。所有样例人物与地点均为虚构。

## 上手

需要 Python 3.10+ 和支持硬链接的本地 POSIX 文件系统，开发实测 Linux / Python 3.12.14。程序只使用标准库。进入本项目目录后运行：

```sh
python3 demo.py
```

演示依次预览、导出、按审计重开、列出收件人可见的人物，最后输出新建临时目录中的分享文件路径。可以直接查看仓库里的[实际分享样例](evidence/sample/share/tree.ged)及[仅供保管者核对的样例审计](evidence/sample/private/audit.json)。

```sh
python3 kinparcel.py list examples/lantern-island.ged
python3 kinparcel.py preview examples/lantern-island.ged --seed @LANTERN@ --direction descendants --generations 3 --private @POCKET@
python3 kinparcel.py export examples/lantern-island.ged --seed @LANTERN@ --direction descendants --generations 3 --private @POCKET@ --out result/share/tree.ged --audit result/local/audit.json
python3 kinparcel.py verify result/share/tree.ged --audit result/local/audit.json
python3 kinparcel.py list result/share/tree.ged
```

八人原谱中，公开文件保留「雾灯 → 浮简 → 芦尺」三人、两个家庭和四条双向成员关系。中间两条亲子链分别保留收养及寄养标记。隐私人「信标蜗牛」阻断通往「霁珠」的唯一路径。另一位受限人物由源数据中的 `RESN` 自动排除。未入选的另一位伴侣也不随子女自动导出。请只发 `tree.ged`，收件人可直接用 `verify` 重开，或导入能读取 GEDCOM 7.0 的软件。到达代数上限会保留边界人物。

## 选择与隐私

- `--seed`、`--private` 均可重复。种子属于第 0 代，`ancestors` 向父母，`descendants` 向子女。多种子取最短方向距离。只有实际走过公开亲子步的家庭进入分享文件。家庭内重新连接已选成员，保留原来角色及子女顺序。
- 程序先阻断隐私人和标有直接 `RESN` 的人、家庭及成员指针。所有 `RESN` 值（包括 LOCKED）均按保守策略处理。没有自动推定在世者；请按掌握的授权填写排除名单。经不同公开路径可达的人仍可入选。预览中的姓名本身也可能含附注，发送前请核对。
- 分享白名单仅含标准文件头、人物、一个公开单行姓名、家庭、双向成员指针以及有支持的 PEDI/STAT 枚举。姓名不可用时输出 `Unnamed`。不导出事件、地址、日期、联系方式、来源、媒体、备注、扩展字段、其他姓名或原标识符映射。编号从 I1、F1 新编，与原编号相同的字面形式可能偶然重合。
- `CHALLENGED` / `DISPROVEN` 的亲子主张和 `@VOID@` 占位不会生成分享关系。保留的 PEDI 是源记录对家庭关系的描述。软件不会推断血缘、性别、在世状态或两人婚姻成立。已经公开的姓名和关系仍可能使亲属认出某人。
- `list`、`preview`、审计和命令参数供本地保管者使用。审计记录输入和结果的 SHA-256、参数、原编号与分享编号映射、被限制记录及特殊边计数。哈希用于比对字节，真实性取决于审计的保管。

## 文件边界与恢复

读取 UTF-8 GEDCOM 7.0 / 7.0.x（含 BOM、LF/CRLF/CR）。只对人物、家庭及直接成员关系执行结构检查。未知记录与附加字段可以输入；本工具的 verify 严格检查自身输出配置。5.5.1、GEDZIP 或希望保留媒体、完整历史事件的档案需要另行处理。有效的非标准或缺少互指的关系请先在原家谱软件中核对。

程序拒绝畸形层级、缺失或冲突的主关系、重复编号、无效种子以及输出路径混放。报错返回 2。源件始终只读；分享目录应独立于源件和审计。已存在的不同内容文件会被保留，同一输入、选项和路径可重试。先以模式 0600 原子发布审计，再原子发布分享件；中途只写出审计时，释放磁盘空间或恢复权限后重新执行原命令。若某个输出有合理的新内容，请使用新路径。可用 `verify --audit` 检查重开后的字节。

## 依据与复现

家谱保管者既提出按分支分享的具体请求，也指出公开记录中的自由文本可能带出受限姓名。两种情境分别决定了代数遍历与字段白名单。[分支导出请求](https://gramps.discourse.group/t/separate-gedcom-exports/5017) · [保密人员导出讨论](https://gramps.discourse.group/t/gedcom-export-of-confidential-people/7993)

[参照、算法边界和阶段验收](docs/design.md) · [项目元数据](project.json) · [V0 原始结果](evidence/v0-result.json) · [V1 测试](evidence/v1-tests.txt) · [端到端演示](evidence/v1-demo.txt)

```sh
python3 evidence/v0_probe.py
python3 -m unittest discover -s tests -v
python3 demo.py
```
