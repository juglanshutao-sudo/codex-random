# 底片对号 · Plate Key

给摄影档案资料员使用的离线命令行工具。把接触表上实际看到的卷号、帧号和物理位置录入 CSV，再与扫描交接盘核对。报告里能找到漏扫原帧、同卷重复标记的位置、重扫的所有版本、目录中多出的帧以及未能识别的文件名。处理过程只读输入，报告送到标准输出。

## 先核对一批

使用 Python 3.9 或以上，无第三方依赖。在本目录运行以下命令。

```sh
python3 plate_key.py demo/contact.csv demo/scans
python3 plate_key.py demo/contact.csv demo/scans --format csv > my-report.csv
python3 -m unittest discover -s tests -v
```

示例含两卷虚构的车站资料、七处接触表记录及九个候选扫描文件。图像是人工生成的 64×48 灰阶 TIFF 测试条。打开 [逐帧清单](evidence/report.csv) 或 [完整机器报告](evidence/report.json)。N07 的 8、8A 分别可交付，8A 的重扫版本是 `day2/N07__08a__v2.TIF`。带着第 2 条第 3 格的信息回找 N07 的 9 号漏扫帧。N07 的 10 出现在两个物理位置，须核对原条。N08 的 8 有两个同版文件，N08 的 11 是零字节占位，12 未入接触表。另有一份无规则文件名等待人工识别。

## 对自己的交接盘

以 UTF-8（可含 BOM）保存 CSV，表头至少含 `roll,frame`。每行代表接触表上的一个实际位置。可增加 `location,subject` 等列，这些字段和原拼写会随报告返回。位置可记作“封套号/条/格”。行号是该 CSV 记录结束时的物理行号。只将登记过的帧视为应扫，不从相邻数字推测缺帧。默认保留卷号大小写，去掉卷号前后空白，帧号支持 1–9 位 ASCII 数字和可选 A 后缀；08a 与 8A 相同，8 和 8A 各自独立，0 帧也有效。

默认递归识别 `任意子目录/卷号__帧号[__v版号].扩展名`。未写版号为 1，显式数值必须是正整数。默认扩展名见 `--help` 与报告中的 extensions。若扫描机使用“卷目录/帧号-r版号.tif”，可指定整条相对路径的 Python 正则。命名组 roll、frame 必填，version 可选。

```sh
python3 plate_key.py contact.csv incoming --extensions tif,tiff \
  --pattern '(?P<roll>[^/]+)/(?P<frame>[0-9]+[Aa]?)(?:-r(?P<version>[0-9]+))?\.(?i:tiff?)' \
  --strict > audit.json
```

报告按接触表首次出现的顺序排列，其次为孤立扫描。一个卷帧只有一条接触记录、每个版号只有一个非空文件时才建议选择数值最大的版号。所有路径、版号、字节数、原始字段和重复行均保留。无法识别的候选文件、符号链接、非法标识单列，扩展名筛除数在 JSON 汇总。CSV 适合表格筛选，JSON 含完整规则、统计和错误详情。退出码 0 表示处理成功，`--strict` 有待核项时退出 1，输入或读取失败退出 2。先完成扫描交接再运行；处理时目录应保持稳定。该工具验证标识和存在性，图像画质、曝光、内容和实际底片位置仍需看图或翻查原条。

## 工作依据与对照

- 美国国会图书馆在 2021 年整理 Anthony Angel 收藏时发现帧号重复、倒序且接触表次序不连贯，工作人员制作逐条位置指南。本工具保留每个冲突位置，请档案员判读。[馆员记录](https://blogs.loc.gov/picturethis/2021/01/ready-for-research-the-anthony-angel-collection/)
- 哥伦比亚大学 Digital Scriptorium 以卷号和帧号做 35mm 的拍摄台账，再和接触表核对。本工具采用实体接触表作为预期清单。该项目还用色卡和量尺检查成像，这属于人工影像质检范围。[项目技术回顾](https://www1.columbia.edu/sec/cu/libraries/bts/digital_scriptorium/technical/image_contribution/imaging_history.html)
- 加拿大文化遗产信息网络建议在数字影像文件名中带入馆藏登记号。可配置命名组让本馆保留已有编号体系。馆内藏品系统仍是登记号的权威来源。[透明片与底片数字化指南](https://www.canada.ca/en/heritage-information-network/services/digitization/how-to-scan-transparencies-and-negatives.html)
- 胶片摄影师记录了扫描顺序改变及跳过某些帧的情况，并对比原套片平扫和由扫描文件生成的接触表。此处按标识追溯缺件，实际图像接触表仍可配合使用。[摄影工作流程](https://github.com/stevekm/contact-sheets)

以上资料于 2026-12-01 查阅。它们支持核对实体与数字对象这一场景，示例异常数量是人工设定的验收条件。

## 开发、验证和复现

| 阶段 | 目标与实际变化 | 验证 | 尚待核对 |
|---|---|---|---|
| V0 | 将物理帧和文件版本拆成两层键，实测补零、半格和跨卷相同标记 | `python3 tests/spike.py` 与 [输出](evidence/v0.txt) | 目录错误与重复物理位置 |
| V1 | 只读递归盘点、严格 CSV、字段保留、保守选版、双格式报告与退出码 | [原始测试输出](evidence/v1-tests.txt)，七项测试含候选守恒、边界及端到端字节重现 | 等待独立审查和复验 |

两个难点是分清同名物理位置与重扫版本，以及在扩展名、大小写、版本号混杂时将每个候选文件准确归到一个位置或异常清单。重建示例可用 `python3 demo/make_scans.py /tmp/plate-key-scans`，目标目录需尚不存在。程序、测试与样例由本项目编写，样例未使用外部照片。运行时仅依赖 Python 标准库。

## 交给下游扫描流程

`python3 plate_key.py demo/contact.csv demo/scans --format handoff` 导出有唯一选定版本的帧，保留物理接触表的源行、选定文件、版本和实际字节数。样例有两帧满足交付条件，其余帧的冲突或缺失可在完整报告逐项处理。加上 `--strict` 可在整批尚有待核项时返回 1。见[实际交接单](evidence/handoff.csv)。

V2 修复了旧 POSIX 文件名可能产生不可解码 JSON 的问题。遇到非 UTF-8 名称时，在写入报告前返回 2，并给出可逆的相对路径字节十六进制。V3 将已解决帧导出成可直接移交的清单。九项测试包括三种输出格式的旧字节文件名回归，并从交接单重新打开每个样本核对长度。物理条带上相同帧号的人工消歧仍需库房记录。[独立审查](reviews/)
