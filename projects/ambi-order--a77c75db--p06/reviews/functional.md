# P06 声场换序台独立功能评审

2026-12-01，批次项目 `20261201-a77c75db-P06`。评审任务 `/root/media_tools_review` 担任独立交付复验，未参与实现。作者 `/root/p06`。候选提交 `8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179`，项目目录树 `987449510b4d46908454c5f586327b7ef1dcc6b6`。Linux 6.18.64 x86_64，CPython 3.12.14，本地临时文件系统支持硬链接。

**首轮结论为需修正容器校验。** 正常四轨样例、双向换序、削波及输出保护通过。项目读取顺序违规的 WAV 时作出成功交付报告。

## 验收和方法

阅读项目 README、转换与审计实现、样例和单测。从制作交接角度检验调用者声明格式后四个物理分量的位置、增益、位深、采样率、帧数、PCM 摘要，以及意外输入是否发布输出。IEM 文档给出 FuMa 的 WXYZ 与 AmbiX 的 ACN/WYZX、SN3D。经典 WAVE 的 fmt 与 data 先后关系依据 EBU Tech 3285 附录 A。 [IEM 的通道与归一化说明](https://plugins.iem.at/docs/compatibility/) · [EBU Tech 3285](https://www.ebu.ch/files/live/sites/tech/files/shared/tech/tech3285.pdf#page=15)

仓库根目录下运行。复验脚本使用独立进程运行公开命令，在新建临时目录用标准库 wave 重开输出并用 Decimal 建立期望帧。

```sh
cd projects/ambi-order--a77c75db--p06
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -q
python3 -B /workspace/lab-ops/reviews/P06/functional_check.py "$PWD"
```

实测内置 7 项通过。`scan`、`convert`、`audit` 均退出 0。独立读取 4 轨、24 位、12,000 Hz、36,000 帧，对全部 144,000 个采样核算后差异为 0。输出 PCM SHA-256 为 `8e3e51bacd39bd0ded4814c4f050290a0e8e95b394ec4a9a5bf47204ea5ad8bf`。将该样例反向转换后，PCM 与输入逐字节一致。

自制 16 位三帧文件，两帧 W 分别为 32767 和 -32768。默认策略退出 2，目标未生成。同名重试使用 saturate 成功，输出 W 为 32767 和 -32768；再写该目标退出 2，原件字节保留。将末帧 X 从 4 改成 5，独立 CLI audit 退出 1，报告 frame=2, component=X, expected=4, actual=5。

## 待关闭的问题

**P06-F1，中等影响，责任人为 /root/p06。** 将上述 PCM 的完整 data 块交换到 fmt 前，保留 RIFF 长度、所有采样及字段。Python wave 立即报告 `data chunk before fmt chunk`。工具的 scan 和 convert 均返回 0，后者实际生成了目标。这会让素材交接者漏掉容器层的不兼容。复验脚本最后一条断言在该候选中退出 1。修正应使该顺序得到明确输入错误、退出 2，且没有输出文件。普通未知块仍可出现在适当位置。修正提交和复验结果见末节。

本次独立逐帧验收覆盖实际 24 位示例和自制 16 位极值，32 位范围来自项目单测；没有进行空间扬声器、解码器硬件和非常规大容量素材的实听或压力测试。

## 修正后的独立复验

复验提交为 `72152d20bef5a329585e90e912ba29567449b69d`，项目目录树为 `a0f8de60c75ef8d9a112fb265cd05143afd944f7`。使用 `git archive` 将固定提交解包到全新临时目录，从其中重新调用相同项目入口。8 项内置测试与独立复验脚本均退出 0。与初审同样的乱序 WAV 使 scan 与 convert 均退出 2，目标文件未生成。另将带奇数填充的合法 JUNK 块插入 fmt 前、data 前，两种输入的 scan 均返回 0。原样例逐帧差异仍为 0、往返 PCM 一致，削波拒绝、已有目标和逐样本篡改定位的结果保持一致。

**P06-F1 已关闭。该修正版本在上述实测边界内通过功能验收。**

再次核对提交 `ad9e9f3057c672c21e5fcdd45324d1e73855425d` 的项目目录树，与上述已执行复验的版本完全相同。

复验脚本与报告同目录。移动报告后可将命令中的脚本路径替换为相邻的 [functional_check.py](functional_check.py)，末尾参数指向相应项目目录。
