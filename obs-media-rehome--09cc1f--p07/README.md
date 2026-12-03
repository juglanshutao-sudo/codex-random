# OBS 素材迁移台

V3 已通过独立复验。[独立终审与冻结版本](REVIEW.md) · [演示或实验产物](evidence/uuid/obs/reopen.json)

OBS 制作者换盘后，可以先预览每个源的旧路径、候选文件和判断依据，再将已确认的路径写入新的场景集合。保留原导出。命令行工具只使用 Python 3.9+ 标准库。

## 范围和验收

处理 OBS 场景集合顶层 `sources` 中内建 `image_source.settings.file` 及本地 `ffmpeg_source.settings.local_file`。网络输入和插件设置保留原值。Windows、UNC、POSIX 旧路径按组件匹配，显式映射要落到目标文件；后缀得分相同的同名文件由操作者逐处绑定。多个源引用同一媒体允许分别处理。预期的验收包括真实 OBS 保存的集合、一组搬迁媒体、歧义保留及人工修复、再次运行零变化、重开读取图片和视频。

困难集中在路径语义与内容完整性。Windows 旧路径可忽略大小写，目标路径需要在本机实际存在。判断冲突时按完整目录名打分。只有受支持的字段可改动，未知源、URL、场景变换及过滤器配置须按 JSON 值保留。

## 依据

- OBS 的 Scene Collections 说明记录了导出和重新导入集合的工作流。[OBS 文档](https://obsproject.com/kb/scene-collections)
- Media Sources 的 Local File 属性区分本地文件和网络输入。[OBS 文档](https://obsproject.com/kb/Media-Sources)
- Image Sources 的 Image File 属性指定本地文件。[OBS 文档](https://obsproject.com/kb/Image-Sources)
- 一名制作者迁移到 SSD 后手动替换多条 file 和 local_file 路径；此处用可核对的文件清单取代全文替换。[迁盘讨论](https://obsproject.com/forum/threads/migrating-obs-to-a-different-drive.182290/)

## 复现样例

在本项目目录运行。第一条命令在临时目录复制素材，复现换盘、预览、绑定、写出、二次检查，再为下一期追加一张图片和第二个媒体根。

```sh
python3 -B demo.py
python3 -B -m unittest discover -s tests -v
```

手动操作时，先到 OBS 的「场景集合 → 导出」保存原集合。以下命令使用随附的真实原生场景。

```sh
python3 -B rehome.py native/menu-export.json --root samples/media
python3 -B rehome.py native/menu-export.json --root samples/media --config sample-rules.json --output rehomed.json
python3 -B rehome.py rehomed.json --root samples/media --config sample-rules.json
```

预览将两条 `title.png` 都列为 `ambiguous` 并列出实际候选。这两张卡片分别为橙色、青色，`sample-rules.json` 示范如何为每项选择目标。视频有一项可信的目录映射。运行应用命令后，在 OBS「场景集合 → 导入」选择新生成的 `rehomed.json`，再切换到导入的集合。样例的禁用网络源保留着回环地址。

## 自己的目录与规则

`--root` 接收本机媒体目录，可多次给出。规则文件可省略。规则中的 `new` 支持绝对路径或相对规则文件的路径，必须位于选中的媒体根内。用任意文本编辑器添加规则。

```json
{
  "mappings": [
    {"old": "D:\\Studio\\Clips", "new": "/mnt/ssd/直播/录片"}
  ],
  "bindings": [
    {"uuid": "f4df624b-9ff2-4ee0-aa3e-62b490380d4d", "field": "file", "old": "D:\\Studio\\Cards\\title.png", "new": "/mnt/ssd/直播/片尾/title.png"}
  ]
}
```

1. 从预览报告复制 `uuid`、`old`，用属性名 `file` 或 `local_file` 填写 `field`。手工绑定允许改名，必须指向实际文件。UUID 绑定能在集合重排后继续使用，旧值变化、同一 UUID 出现多次或源已删除时会报错。旧格式仍可用 `pointer` 替代 `uuid` 和 `field`；成功时报告提醒它依赖位置。多源共用旧路径的旧规则会拒绝执行，请重新预览并按 UUID 确认。
2. 工具优先尝试最长的目录前缀映射，因此旧盘仍在线也可以迁移。已经位于映射目标目录内的有效文件会保留，其他现存文件在没有有效映射时保留。映射的候选必须是可用的实际文件，失配会记录在 `attempted_mapping`。
3. 其余路径先取同名候选，再从文件名往上逐组件计分。唯一最高分可写入。仅文件名匹配时得分为 1，操作者应在预览核对文件身份；哈希和媒体内容未参与这一步。并列最高分列为 `ambiguous`；查无候选列为 `missing`。Windows 旧路径的自动候选忽略大小写，POSIX 旧路径保留大小写。
4. 以 `--output` 写出新副本。已有文件名会触发错误，避免覆盖输入或上次修复结果。标准输出为 JSON，可用 `> result.json` 留下记录。输出集合内的路径是本机绝对路径，换到另一台设备时，针对那台设备重跑命令。

| 退出码 | 含义 |
|---|---|
| 0 | 所支持的已填媒体属性均已确定。 |
| 3 | 有歧义、丢失、格式异常或需要人工选择的路径。指定了输出时会写出已确定项，其他项保留原值。 |
| 2 | 文件、参数、规则或 JSON 错误。看标准错误，修复后使用新的输出名重试。 |

`external` 跳过网络输入，`unsupported_source` 保留其他内建或插件源，`empty` 保留未选择文件的源。原生场景项引用、分组与过滤器值保留。扫描越出媒体根的符号链接时跳过。样例素材为本项目原创几何图案与程序生成的 FFmpeg 测试视频，生成与原生核验见 [native](native/)。

## 批量确认同名素材

对于几十个同名卡片，先导出一份候选单。每行记录源名、稳定 UUID、原值及按序排列的候选路径。在各条目的 `select` 中填入从 1 开始的候选编号；未填写的值为 `null`。按源名称和候选路径确认。例如样例的 Amber card 选 amber 目录，Teal card 选 teal 目录。

```sh
python3 -B review.py prepare native/menu-export.json --root samples/media --sheet choices.json
# 在编辑器中填好 choices.json 的每个 select。
python3 -B review.py freeze native/menu-export.json --root samples/media --sheet choices.json --output confirmed.json
python3 -B rehome.py native/menu-export.json --root samples/media --config confirmed.json --output confirmed-scenes.json
```

两步均可添加同一个 `--config` 合并已有映射和绑定。冻结时重新枚举实际候选、核对所有待确认源。来源重排可正常继续；如果目录中多了一张同名图、选择序号越界、行重复或漏选，命令返回 2 并保留旧单据。重新生成一个新文件名的候选单后再核对。生成的规则可直接应用到同一组 UUID 的下一次导出。

## 验证材料

- [V0 路径机制实验](evidence/v0.txt) 覆盖 Windows、UNC 和 POSIX。
- [预览](evidence/menu-preview.json)、[逐处写入报告](evidence/menu-apply.json)和[二次扫描](evidence/menu-second-pass.json)对应同一个真实集合。
- [端到端摘要](evidence/demo.json)列出全部 JSON 差异，也验证添加新源和第二个根。
- [回归测试](evidence/v1-tests.txt)覆盖重名、共享媒体、URL、过期绑定、输出重名、符号链接和错误恢复。详细阶段记录见 [STAGES.md](STAGES.md)。

留档的 [修复副本](evidence/menu-repaired.json)与实际原生验证所用机器的绝对路径对应；在自己的机器上使用上述命令新生成副本。

按独立评审的同路径交换场景运行 `python3 -B tests/uuid_replay.py`。对照[修复前后数据](evidence/v2-v3-result.json)、[冻结规则](evidence/uuid/frozen.json)、[真实 OBS 重开](evidence/uuid/obs/reopen.json)及[最终测试记录](evidence/v3-tests.txt)。
