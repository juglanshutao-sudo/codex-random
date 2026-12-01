# Grade Parcel

把剪辑镜头表和一份 ASC CDL 校色集合交给后期助理，即可输出每镜头一个同名 `.cc`。交接清单按剪辑顺序记录引用的原始 grade ID、十个参数的原始数值文本及校验和。同一校色可以用于多个镜头。

## 五分钟交接

需要 Python 3.10+。示例含三条镜头记录，车厢内的两个镜头共用暖色校正，站台镜头使用带 DIT 注记的冷色校正。下列命令在本目录运行。

```sh
python grade_parcel.py audit examples/shots.csv examples/night-train.ccc
python grade_parcel.py pack examples/shots.csv examples/night-train.ccc night-train-delivery
python grade_parcel.py verify night-train-delivery --sources examples/shots.csv examples/night-train.ccc
```

[示例清单](examples/parcel/manifest.json) 和[站台镜头侧车](examples/parcel/NT_034B.cc)可直接打开。`NT_021A.cc` 与 `NT_041A.cc` 的相同校验和表示两个镜头引用了同一条、未经改写的车厢校色。校验和对文件字节计算，包含 XML 的文本排版。输入文件名和 SHA-256 分别出现在清单的 `sources`。成功时 `audit --json` 的输出与 `pack` 的清单一致。

`audit` 只读。`pack` 需要一个已经存在的上级目录及全新的目的目录名。程序先验证完整输入，再在同一文件系统暂存侧车和清单，最后一次性独占发布。重跑时选新目录，或以只读命令检查原始材料。成功退出码 0，数据或保存失败为 1，命令参数错误为 2。

## 接收方复验

只有收到的交付目录时，运行 `python grade_parcel.py verify examples/parcel`。程序使用磁盘上的实际内容，核对名单和文件名、每份侧车中的 grade ID、十个原始参数文本和 SHA-256。额外文件、缺失项、重名、符号链接或不合法清单都会得到对应诊断。它以收件人手头这份清单作为依据。

有原始剪辑表和 CCC 时，再加 `--sources examples/shots.csv examples/night-train.ccc`。它从两个原件重新推导整份清单，包括顺序、每一份 XML 的预期摘要、集合元数据和源文件记录。原件可放在新路径，但应保留原文件名。即使交付件内部完全自洽，此模式也能指出重新排列的剪辑顺序。检查前请等文件传输结束。需要可验证的签发人身份时，应从可信来源独立获取制作原件；清单本身没有签名。[复验演示](evidence/v3-receipt.txt)

## 输入约定

| 项目 | 接受的输入与处理 |
|---|---|
| 镜头表 | UTF-8 CSV，可带 BOM，表头精确为 `shot,grade_id`。镜头号 1–96 个 ASCII 字符，以字母或数字开头，余下可含字母、数字、下划线、短横线。拒绝设备名和忽略大小写后重复的镜头号。 |
| 校色 ID | 区分大小写，允许 `/`，从 XML 原样匹配，例如 `platform/cool`。每个源校色均须有唯一非空 ID，前后不能带空白。 |
| 交换档 | 每个输入最多 16 MiB。CSV 至少一行镜头。CCC 根节点为 `ColorCorrectionCollection`，接受无命名空间、`urn:ASC:CDL:v1.01` 或 `urn:ASC:CDL:v1.2`。接受默认及显式前缀的 ASC 元素。发布时规范为无前缀名称。拒绝 DTD。 |
| 标准字段 | 每个校色须恰有一个 SOPNode 和 SatNode。Slope、Offset、Power 各含三个按 RGB 排列的有限数，Saturation 含一个。斜率和饱和度 ≥ 0，幂 > 0，偏移允许负值。接受 ASCII 十进制数与科学记数法，拒绝溢出或下溢到零的 double。 |
| 元数据 | 保留每条校色 XML 子树、注记与继承的命名空间。集合的描述及外部命名空间子元素以可解析 XML 片段保存在清单。如果厂商子元素的无前缀名称与同位置的 ASC 标准字段重名，写入者须为厂商元素提供明确前缀，否则会因下游歧义而拒绝。工具不复制外部图片、LUT 或被链接资源。 |
| 输出平台 | 在支持 `renameat2(RENAME_NOREPLACE)` 的 Linux 文件系统实测。代码也调用 macOS 独占重命名和 Windows 原生重命名，这两个平台未实测。在不提供独占重命名的平台会报告错误。 |

任一个未使用的源校色也须有效。镜头缺少 ID 时错误带 CSV 行和镜头号，修正输入后重跑。日志和清单涉及制作名称或注记，接收人可据此决定分享范围。完整外观还取决于工作色域、LUT 和显示链。输出针对元数据交换，未做实拍素材或调色台视觉验收。

## 需求依据与技术参照

- Silverstack 允许在 EDL 中引用外部 CCC。ShotHub 展示按 bin 批量导出并选定命名规则的制片操作。Grade Parcel 面向只有外部镜头表和 CCC 的交接，增加显式关联与整包可重放验证。工具未实施 EDL 导入。该 CSV 约定尚无片场用户试用数据。[Silverstack](https://kb.pomfort.com/silverstack/hands-on/exchanging-data/edl-export/) · [ShotHub](https://kb.pomfort.com/shothub/look-library/export-looks/)
- OpenColorIO 的 per-shot grades 展示按镜头名读取 CC、按 ID 读取 CCC 以及使用含斜线的 ID。这个消费端例子没有制作交付清单。其源代码明确校验零幂、负饱和度等边界，Grade Parcel 对齐了这些域。[OpenColorIO 场景示例](https://opencolorio.readthedocs.io/en/latest/guides/authoring/contexts.html#per-shot-grades) · [参数校验实现](https://github.com/AcademySoftwareFoundation/OpenColorIO/blob/main/src/OpenColorIO/ops/cdl/CDLOpData.cpp)
- cdl_convert 可以转换多种剪辑和调色格式，其解析文档特别区分校色和集合层级描述。本工具只接收 CCC，将集合说明带入清单以保留输入和观看上下文。[cdl_convert](https://cdl-convert.readthedocs.io/en/latest/api/parse.html#parse-ccc)
- ARRI 将九个 RGB 分量及一个全局饱和度定义为传递到后期的基本校色信息，并区分其与 3D LUT、输出变换的含义。这决定了测试核对的分量与产品范围。[ARRI Color FAQ](https://www.arri.com/en/learn/camera-systems/image-science/color-faq)

## 复现和阶段记录

```sh
python evidence/probe_v0.py
python evidence/receipt_demo.py
python -m unittest -v
```

| 阶段（2026-12-02 北京时间） | 目标、实作与实测结果 | 仍待检验 |
|---|---|---|
| V0 | 实现校色筛选、校色参数域检查及携带继承声明的子树拆分。用独立的 ElementTree 逐一匹配 3 条选择的 30 个预期数值文本和 vendor 注记，并证实三个负例失败。[原始记录](evidence/v0.txt) | 整包发布失败时的数据一致性。 |
| V1 | 新增 CSV 审查、来源及侧车 SHA-256、集合元数据、CLI 及独占目录发布。[审查示例](evidence/audit.txt)；[端到端测试记录](evidence/v1-tests.txt)。注入第二份侧车磁盘写入失败与发布竞态，均保全原目的地并清理暂存。实际用 OpenColorIO 2.5.1 打开三份默认命名空间样品。该读取器忽略并警告自定义 lab:Note，但从 CC 读出了预期斜率和饱和度。 | 下游读取器对 prefixed ASC 元素和厂商扩展的处理、接收端复验流程。 |
| V2 | 修复独立评审发现的显式前缀侧车在 OpenColorIO 报 Missing CDL tag 的问题。标准 ASC 标签输出为默认命名空间下的无前缀名称，vendor 子树保留原来的默认命名空间、属性和标签。用另一套手写的带前缀样本检验继承命名空间及无命名空间扩展。OpenColorIO 2.5.1 的 ASC clamped CPU 变换对四份 CC、每份四个像素，与独立标量公式的最大分量差为 0.00000592。[实测记录](evidence/v2-ocio.txt) | 接收人复验整包。 |
| V3 | 新增收件方 verify 与可选原件复核，从磁盘重开包、逐一比对内容。将站台的侧车换为车厢侧车、改写注记、调整清单顺序，分别复现定位诊断。[交接实测](evidence/v3-receipt.txt) · [九组测试](evidence/v3-tests.txt)。另实测 OpenColorIO 遇到合法的标准 Power 后紧接同名外部默认命名空间字段，会取后者的 4/5/6；现在拒绝这个有歧义的输入。 | 商业调色台、实拍观看和非 Linux 发布未实测。 |

[独立复核记录](docs/reviews/P08-workflows.md) 保留冻结 V1 上的原始问题，并可用 V2 实验重演修复。

可选的 [OpenColorIO 验证程序](evidence/ocio_probe.py) 在额外安装 opencolorio==2.5.1 的 Python 环境运行。使用 `python evidence/ocio_probe.py`，脚本生成临时交付目录，复核 ID、十个参数、厂商注记和实际像素变换。选用 ASC clamped 模式；读取器对于自定义元数据的告警保留在原始记录中。

程序、虚构的 Night Train 镜头与数值、测试及文档为本项目原创，按 [MIT 许可证](LICENSE) 发布。参考资料由各自作者提供，未打包其源码、素材或文档。主程序及默认测试仅用 Python 标准库。
