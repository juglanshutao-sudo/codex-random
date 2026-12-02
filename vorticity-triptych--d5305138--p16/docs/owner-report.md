# P16 owner report — V1 complete, independent review pending

**V1 的完整 72 秒静默短片、三幅印作、编码后跨章接触表和可重放数值材料已经完成。** 七项语义测试通过，实际 ffprobe 数帧与 FFmpeg 全帧解码通过，负责人已实际打开跨章帧及全部三幅印作。独立艺术审阅与 V2 尚待根代理安排；本报告不是独立验收签字。

项目：`20261202-d5305138-P16`；目录：`vorticity-triptych--d5305138--p16`；负责人：`/root/p16`。所有修改仅在本项目内，Git 保存与共享索引由根代理处理。

## 作品与交付

| 交付 | 路径 | 实际规格 |
| --- | --- | --- |
| 完整短片 | [tidemarks.mp4](../outputs/master/tidemarks.mp4) | 72.000000 秒；1920×1080；24 fps；1728 帧；无音轨；7,760,914 字节 |
| 印作 I：分离 | [01-separation.png](../outputs/master/prints/01-separation.png) | 20 秒状态；4200×2800；300 dpi 元数据 |
| 印作 II：交换 | [02-exchange.png](../outputs/master/prints/02-exchange.png) | 42 秒状态；4200×2800；300 dpi 元数据 |
| 印作 III：余韵 | [03-afterimage.png](../outputs/master/prints/03-afterimage.png) | 63 秒状态；4200×2800；300 dpi 元数据 |
| 跨章接触表 | [chapter-contact-sheet.png](../outputs/master/chapter-contact-sheet.png) | 从最终编码 MP4 提取的 12 帧；2220×1160 |
| 三联整页预览 | [print-triptych-preview.png](../outputs/master/print-triptych-preview.png) | 三幅实际印作缩图；2600×680 |
| 冻结事件谱 | [tidal-seam.json](../recipes/tidal-seam.json) | seed 1139；三章、外力、染料、障碍与材质 |
| 完整状态 | [checkpoints](../outputs/master/checkpoints/) | 288、576、864、1152、1440、1728 帧六个 NPZ |

视觉由青蓝和铁赭两种矿物色构成。第一章 0–24 秒，两团卷曲物质分居封闭隔板两侧；第二章 24–48 秒，隔板分八次打开，持续旋转把两团物质拉成共享色带；第三章 48–72 秒，在所有染料源与外力已结束后，保留流动的衰减和互换位置后的长弧。开场由空纸起势，结束保留残留形态，没有淡黑遮去最后状态。这是作者的构图意图，仍需独立观察判断时间节奏是否成立。

同一流体状态生成影片和印作，没有为印作重新安排色带。输出的印作图像为 4200×2800，版心导出为 3840×2160；速度网格为 320×180、染料网格为 960×540，因此不将高分辨率导出称为原生 4K 数值细节。

## 核心机制与可重放性

`tidal/core.py` 实际维护 MAC 交错速度 u/v、单元中心压力和两个被动染料浓度。每个子步执行 RK2 半拉格朗日速度自平流、黏性及外力、带阻尼的速度更新、闭合面清零、逐连通域定标的稀疏压力投影，然后做有界 MacCormack 染料运输。匹配的离散散度与压力梯度用于数值不可压约束。外壁和障碍法向速度为零，切向允许滑移。事件谱添加加速度和染料，不指定图像路径，也不覆盖演化速度。

完整 checkpoint 保存 u/v、压力、染料、帧索引、开口、配置、事件谱、数值版本和状态校验。保存先写临时 NPZ 再原子改名。测试比较连续运行和 checkpoint 恢复后的逐数组状态，覆盖隔板从两个流体连通域变成一个的时刻。它不是只存 seed 后重开一次的替代品。当前环境得到字节级一致；不承诺不同库版本与处理器下浮点结果逐字节一致。

冻结谱 hash：`646f14665930cdb224d65ccdf6a6b71748a0d059d756c23f979de12117438959`。
最终状态 hash：`f5bce1b284ba8c7ac5bc20aa6eb461af55d45c2352528825f52216a28e65a1c4`。

## 实际运行命令与结果

以下命令在本项目目录中实际执行；CLI 参数和真实输出保存在 `evidence/` 与最终报告中。环境为 Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0、Pillow 13.0.0 和 FFmpeg 7.1.5，详见 [environment.json](../evidence/environment.json)。

```bash
python3 -m unittest discover -s tests -v
python3 -m tidal make-score
python3 -m tidal probe
python3 -m tidal directions
python3 -m examples.timing_study
python3 -m tidal render
python3 -m tidal render --segment-budget 2 --recover-state outputs/recovery/frame-0576-original.npz
python3 -m tidal verify-media --output outputs/master
python3 -m tidal resume --checkpoint outputs/master/checkpoints/frame-0576.npz --frames 24 --output outputs/scratch/resumed-0600.npz
python3 -m tidal --help
```

分段恢复命令实际重复三次，各自完成两段，最终合为完整 1728 帧。`--segment-budget` 限制一次调用的计算量，不改变影片时长。新的独立重建应指定新输出目录，例如 `outputs/scratch/rebuild`；已有成片只有校验和匹配才被复用。详细 FFmpeg 参数、逐段结果、状态来源及连续哈希保存在 [render-report.json](../outputs/master/render-report.json)。编码使用 libx264、medium、CRF 18、yuv420p；最终小体积来自构图的稀疏内容与正常视频压缩，没有缩短或降格为低分辨率样片。

| 检查 | 实测结果 | 证据 |
| --- | --- | --- |
| 独立语义风险测试 | 7 项通过，1.490 秒；包含投影、已知梯度、边界、参数错误及精确恢复 | [v0-core-tests.txt](../evidence/v0-core-tests.txt) |
| V0 随机场投影 | 散度 L2：1890.9151880346121 → 8.121894372411767e-13 | [v0-probe.json](../evidence/v0-probe.json) |
| 最终谱低分辨率全程 V0 | 1728 帧有限；投影散度 L∞ 峰值 1.0667248334650381e-13；闭合面速度 0 | 同上 |
| 正式网格逐帧记录 | 连续 1–1728；投影散度 L∞ 峰值 1.318117490156645e-11；闭合面速度 0 | [simulation.csv](../outputs/master/simulation.csv) |
| 正式染料范围 | 全程最小 0.0，最大 2.0616390705108643；预设界限 [0,4] 内 | [media-verification.json](../outputs/master/media-verification.json) |
| ffprobe 实际数帧 | 1728 decoded frames；72.000000 秒；1920×1080；24/1 fps；无音轨 | 同上 |
| 全片实际解码 | `ffmpeg -xerror -v error -i outputs/master/tidemarks.mp4 -f null -`：exit 0，stderr 为空 | 同上 |
| 三幅实际 PNG | 全部可解码，4200×2800；约 300 dpi | 同上 |
| 已生成正式 checkpoint 公共 CLI 重开 | frame 576 → 600，状态 hash `98d929625ee28c03a20fa3e6d0c8ed4e7f139d823f53140609732f1daea6df9a` | [master-checkpoint-reopen.txt](../evidence/master-checkpoint-reopen.txt) |
| 两个真实 CLI 失败分支 | 明确错误文本，exit 2 | [cli-errors.json](../evidence/cli-errors.json) |

早期测试确实先得到缺失模块错误，保留在 [v0-before-implementation.txt](../evidence/v0-before-implementation.txt)。最终七项中的参数验证是 V1 补充，最初 V0 是六项。没有把初次失败改写成成功。

第 24 秒两种染料跨中线比例均约为 0；第 48 秒青蓝位于右侧的比例约 0.4782、铁赭位于左侧约 0.6402；第 72 秒约为 0.5783 和 0.7300。48–72 秒的记录动能由约 0.003977 降至 0.00008950。这些是运输与衰减的记录，能支持“交换后余动”的机制说明，不能代替艺术判断。染料含有注入和声明的衰减，不能把上述浓度总量当成守恒误差实验。

## 中断事实与完成恢复

第一次连续 MP4 渲染的会话 25218 丢失，负责人自行轮询也得到 `Unknown process id`。日志停在 1008/1728；缓冲 CSV 最后完整行是 999；可用完整 checkpoint 是 576。对 3,407,920 字节残片实际执行 ffprobe 得到 exit 1、`moov atom not found`。确切终止原因没有证据，不推定是哪个执行器策略。

修复后的编码器关闭六个独立 12 秒段，每段实际解码数帧后才原子保存状态并写完成记录。重建 0–576 前缀后，状态 hash 与保存的原始 576 checkpoint 完全一致：`4ff9743830b1038cfc7ec7a2301c15d9b661c076d3b7e975877af8743a424830`。576–864 段实际从该原始 checkpoint 载入，其余段串接新状态。最终 concat 使用流复制；没有复制旧成功日志或用短片填补缺帧。恢复后的六段累计渲染耗时 780.488 秒，未包含失败的初次运行。

原始 checkpoint、失败日志、缓冲轨迹与 ffprobe 错误记录都保留在 [恢复记录](render-recovery.md)、`evidence/recovery/`、`outputs/recovery/`。损坏残片仅位于已忽略的 `outputs/scratch/interrupted-tidemarks.mp4`，不属于提交成品。通过最终全解码后，只删除与完整成片重复的六个分段 MP4，共 7,764,717 字节；分段 JSON、CSV、日志和全部六个精确状态保留。影片和印作质量未改变。

## 实际视觉观察

负责人通过图像工具实际打开：四方向比较、全程时序比较、全部三幅 4200×2800 印作、三联整页预览、最终编码后 12 帧接触表、编码第 0 与第 1727 帧，以及第 40 秒的编码帧。最后一次检查覆盖原先上下文截断未能观察的预览；没有仅凭文件存在就记作看过。

- 第一章的负空间把两团材料分开；从轻色笔列逐渐旋成卷曲，较晚帧仍保留独立形态。
- 第二章的两条主体带在 40–47 秒跨过中心，青蓝与铁赭没有退成均匀灰褐；长弧与较细回卷提供不同粗细。
- 第三章的主体颜色位置确实变化，长斜带保持两端回旋。接触表中的 64 与 71 秒变化较小，符合余韵意图，但完整观看中的停留是否过长仍交由独立审阅。
- 三联预览显示版心和题签完整，画面未覆盖题签；第一幅较松，第二幅横向拉伸，第三幅弧线占幅较大。全尺寸文件的边缘柔化可见，受有限染料网格和材质选择共同影响。
- 首帧为空纸和尚淡的标题，末帧保留完整残留形态及章节标签；未观察到错误画布、丢失字形或整帧损坏。

这些是生成图像与实际编码帧观察，不是浏览器截图。没有实际播放影片、声音、浏览器交互、物理打印检查，也没有独立艺术批准。完整解码证明媒体可解码，不证明观看节奏已经通过。

## 参照、差距与限制

三项一手参照实际阅读记录见 [sources.md](sources.md)：[Mark Harris / GPU Gems 38](https://developer.nvidia.com/gpugems/gpugems/part-vi-beyond-triangles/chapter-38-fast-fluid-dynamics-simulation-gpu) 的流体分步与投影；[David Li / Fluid Paint](https://github.com/dli/paint) 的作者源码与染料笔触连续性；[Memo Akten / SHM](https://memo.tv/projects/2019/shm/) 的官方项目及时间结构文本。Fluid Paint 没有浏览器试玩，SHM 嵌入影片没有播放。未拷贝外部图像、音乐、视频或求解器源码。

本作是二维恒密度、切向滑移流体，开口通过离散掩模变化，不模拟移动闸门的排水动量；没有自由液面、三维体积、颜料化学或真实流体标定。染料运输有界但不严格守恒。固定纸纹、光学吸收和浓度梯度边缘为显示变换，不反作用于物理场。印作 dpi 元数据不等于完成了印刷打样。与 Fluid Paint 的实时手绘交互和 SHM 的声光体验均存在明确范围差异。

## 独立审阅与有价值的 V3

根代理应冻结这一 V1，并安排独立观察者先看作品，再看作者解释，分别记录视觉判断、数值机制和恢复可靠性。V2 只记录真实审阅发现及修复；本轮中断恢复属于 V1 生产修复。

V3 建议在同一冻结谱上比较当前有界 MacCormack 与保守限通量染料运输：记录带源项和衰减修正的质量余额、非负与过冲、细色带宽度及计算成本，实际打开对应帧，只有材料连续性和作品表现同时改善才采用。这针对长期输运后细部软化的真实方法差距。若独立艺术观察先发现章节过渡或末段停留不清晰，应优先改事件谱与时间结构并重渲染，而不是以增加标题或文档代替深化。

## 保留材料与移交

[artifact-manifest.json](../evidence/artifact-manifest.json) 列出交付文件路径、字节数和 SHA-256；[artifact-retention.json](../evidence/artifact-retention.json) 记录只移除重复分段、隔离损坏残片的策略。必须保留完整主片、三幅印作、两个预览、实际编码样帧、全部正式 checkpoint、原始恢复 checkpoint、完整数值轨迹、冻结谱、源代码、依赖、实验与失败原始证据。`outputs/scratch/`、`__pycache__/` 和字节码不属于交付。

主片 SHA-256：`6c126cb2f92ca1ccaeb7901be7c90956fc5b01406a742df5517f8f19fe4a3358`。
