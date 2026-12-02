# P16《潮痕三联》V3 作者交付报告

## 当前交付

**完整 V2 修复与实质 V3 已完成作者侧验证，待原独立 reviewer 复验。** 本项目是 category A 原创计算影像：保留原有 72 秒三章主片和三幅印作，新增同一真实流场中的守恒材料版、72 秒并排对照片、三幅新印作、跨章编码帧接触表、质量曲线、全部六个完整配对状态，以及可编辑、可保存重开的 CLI。没有把研究小样当作成片，也没有缩短时长。

优先观看 [V3 守恒材料片](../outputs/v3/tidemarks-conservative.mp4) 与 [三联预览](../outputs/v3/conservative-print-preview.png)；比较判断看 [完整并排片](../outputs/v3/transport-comparison.mp4) 和 [matched print sheet](../outputs/v3/matched-print-sheet.png)。[原始 V1](../outputs/master/tidemarks.mp4) 与 [原印作](../outputs/master/print-triptych-preview.png) 完整保留。[V1 作者报告](owner-report-v1.md) 是当时原字节归档，其“待评审”状态属于历史。

## 作品与材料选择

构图的三个时间角色保持不变：前 24 秒让蓝绿与赭色分别形成自己的回旋；24 秒起分八次打开闸门，已有速度和后续外力把两色拉入共同长带；43 秒停止染料、45 秒停止外力，余下阶段让彼此交换位置后的长回弧变淡。门和来源只修改真实数值状态，图像不是给定流线或反应扩散伪装。

作者实际打开了 13 张最终文件，包括全部三幅 4200×2800 新印作、两套跨章编码后接触表、首末实际编码帧、40/71 秒对照编码帧、质量曲线和原 V1 预览。[逐文件哈希与观察](../evidence/v3/owner-inspection.json) 已保存。守恒版在第一章损失了一部分清晰内环，在第二章减少了色带内部细纹；第三章的长外缘更安静、更连续。这与“余韵”希望留下的缓慢返回相合，因此把守恒版设为 V3 首选展示，接受较软的峰值和纹理。放大第三印作和末帧仍能看见细小条阶，未声称全部消除。原版与对照版均留下供审美反证，不用质量曲线代替视觉判断。

没有实际视频播放器播放、音画联动体验、浏览器截图或物理印刷证明。接触表能检查跨章构图，不能验证 24 秒慢收束在实时观看中的成败；该项需独立观看。印作导出像素大于数值网格，明确不是原生 4K 仿真细节。

## V2：真正的红 → 修复 → 绿

独立 `P16-CR-001` 的实际触发是：只把原始 frame-864 checkpoint 的 `metadata.gap` 从 0.52 改为 0，数组和旧 state hash 不变，旧加载器仍接受。reviewer 记录了 564 格几何改变、连通分量由 1 变 2、新闭合面速度 0.2677453，以及实体内非零染料；零步 resume 还会保存这个状态。作者没有修改这些 reviewer 原始材料。

[实际 red](../evidence/v2/checkpoint-red.txt) 在修复前观察到了损坏开度接受、几何身份不变和非法边界可保存；随后加入 `tidal-checkpoint-2` 完整包络与显式迁移。新身份绑定格式、数值版本、几何重建版本、完整配置、事件谱、帧数、开度、掩码摘要及所有数组 dtype/shape/bytes。还根据 end-of-step 语义重建并核对开度，检查有限性、规范类型、闭合面速度、实体压力/染料与浓度范围。坏开度不会被静默忽略或修正。

[green 记录](../evidence/v2/checkpoint-green.txt) 为 12 项通过；[真实 CLI 与原版全分辨率重演](../evidence/v2/probe-01/result.json) 显示损坏输入 exit 2、现有输出不变，合法 V1 576→864 的 u/v/p/dye 逐字节等于历史 frame 864。288 步耗时 209.948 秒；迁移样例单独保存，原文件不改。V3 数值家族升为 `mac-rk2-transport-2`，仍严格接受合法 V1 和已经产生的 V2 旧数值包络，原 identity 与新版本在迁移元数据中暴露。详细格式与兼容边界见 [checkpoint-v2](checkpoint-v2.md)。

本报告只声明作者修复与作者验证，**不关闭 P16-CR-001，也不冒签独立复验**。

## V3：完整物理差距、控制与负结果

V3 解决的是原染料输运不守恒的问题。实现共享面通量、MC 重建、多维增益/损失通量限制和 SSP RK2，未做逐步总量重缩放或换色。先冻结 [协议](transport-v3-protocol.md) 和参数，再运行解析平移诊断及完整主实验。阅读 Zalesak 原论文、Gottlieb/Shu 原论文和 Clawpack 官方限制器文档的具体范围与链接已在协议保留。原 V1 的 Harris / David Li / Memo Akten 作者参照及四个真正不同的视觉方向仍在 [sources](sources.md) 与 [visual decisions](visual-decisions.md)。

主实验使用同一冻结事件谱、320×180 速度、960×540 染料、共同 float64/RT0 重建、相同源数组与模型时间。速度/压力只更新一次，六个边界都与历史 V1 u/v/p 一致。控制组的算法是 bounded MacCormack，但因为 V1 是 float32/双线性切向插值，这个控制组的染料不是原 V1 染料逐字节再现。这个差异在 README、协议和结果页中均明确说明。

| 核心测量 | MacCormack | FCT |
| --- | ---: | ---: |
| 最大绝对总质量残差 / 累计投入 | 0.0451426（4.5143%） | 5.0242×10⁻¹⁵ |
| 最终有符号残差 | +0.0072465355 | −3.1225×10⁻¹⁶ |
| 最终实测质量 | 0.0809018562 | 0.0736553207 |
| 标量输运 wall time | 600.09 s | 1684.59 s |
| 标量子步数 | 2021 | 5300 |

分母是**累计投入** 0.1680064396，不是最后剩余量。最后预期质量为 0.0736553207；控制组这里是净增加而不是数值丢失。FCT 的本次标量耗时为 2.807 倍，多个峰值/gradient variation 更低，细丝保留并非全面占优。比如 20 秒赭色峰值由 1.99177 降到 1.79224，42 秒两通道 variation/mass 由 54.9276/58.9889 降到 46.8538/51.7997。完整正负结果、时步/正性/CFL/边界与质量口径见 [V3 results](transport-v3-results.md)。

实测 outgoing-sum CFL 最大 0.79982795，每秒一次的细格采样散度最大 1.13443×10⁻¹¹（逐帧账本另存粗格投影散度），全部 3456 行数值有限、闭合面速度为零，浓度非负；规定饱和和几何损失均为零。独立质量账本不会被实测质量重置；它从原零状态累计投入和规定损失。精度、散度或质量通过都不是美学通过，也不是无限分辨率物理正确性证明。

## 实际运行、媒体与重开证据

以下命令均已实际执行；终端原始输出保留于所列文件。耗时长的主实验按 288 帧闭合段运行，root 的真实前台 session 66439 完成剩余四段，并于 2026-12-02 12:06:24 UTC exit 0。曾尝试的 detached Popen 没有得到跨调用持续运行证据，记录为未持续，未伪造成功；其原日志及修正为前台 driver 的历史保留。

| 操作 | 实际命令入口 | 结果与原始证据 |
| --- | --- | --- |
| 最终语义测试 | `python3 -m unittest discover -s tests -v` | 17/17，13.072 s；`evidence/v3/all-tests-final.txt` |
| 完整实验 | `python3 -m examples.finish_comparison_v3`，内部运行公共 `compare-transport --segment-budget 1` | 完成 1728/1728；`evidence/v3/driver-completion.json`、`driver-runs/`、`root-driver-01.log` |
| 主实验配对继续 | `python3 -m tidal resume-pair --checkpoint outputs/v3/checkpoints/pair-0288.npz --frames 24 --output outputs/scratch/v3-public-pair-0312.npz` | 八个物理数组、确定性账本和 flow chain 一致；`public-pair-replay.json` |
| 编辑参数 | `python3 -m tidal compare-transport --study examples/transport-study-small.json --recipe recipes/tidal-seam.json --output outputs/scratch/v3-edited-study --segment-budget 1` | 真实完成一个 288 帧段，明确 pending；`edited-study-cli-result.json` |
| 第六状态包装 | `python3 tools/checkpoint_parts.py pack outputs/v3/checkpoints/pair-1728.npz` | 三片、原字节 SHA 保留；`checkpoint-1728-pack.json` |
| 原样运行 root 包装验证 | `python3 tools/verify_checkpoint_parts.py` | 六份整文件及逐数组字节一致，八种故障拒绝；`checkpoint-transport-verification.json` |
| 纯 Git 索引恢复及全媒体重验 | `python3 tools/verify_tracked_checkout.py` | 初始无 raw pair；六份恢复并严格加载，两片全解码 exit 0；`tracked-only-verification.json` 与全部 stdout/stderr |

两部新片均实测为 **1920×1080、24 fps、72.000000 秒、1728 帧、无音轨**。`ffmpeg -xerror -v error -i … -f null -` 全部解码 exit 0，stderr 空；`ffprobe -count_frames` 实际计数。纯索引副本中又真实重做完整验证，而非复制工作区成功日志。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `outputs/v3/transport-comparison.mp4` | 6,074,831 | `5763a580e84da8c1def5ebd615cded1f432e90f3923a6874db49a83981825476` |
| `outputs/v3/tidemarks-conservative.mp4` | 7,565,192 | `b8ee94c38f162a1098383ac5ce200505e058b63235cb14a56f7cb7740d9078d3` |
| 原 `outputs/master/tidemarks.mp4` | 7,760,914 | `6c126cb2f92ca1ccaeb7901be7c90956fc5b01406a742df5517f8f19fe4a3358` |

## 传输适配、保存范围与身份

root 作者贡献了 `tools/checkpoint_parts.py`、八类故障验证脚本和说明，原因是原始约 17 MB NPZ 通过 connector 实际遭遇 HTTP 400、16 MiB 请求体上限。作者已验收：保留原 ZIP 字节，6 MiB 分片；没有重新压缩、量化、改数组或改状态身份。六份共 18 片与六个整文件清单是要保存的正式载荷；raw NPZ 只是忽略的可重建缓存。首次克隆运行：

```bash
python3 tools/checkpoint_parts.py restore
python3 -m tidal verify-comparison --output outputs/v3
```

这项包装属于环境适配，不是数值创新，也不是独立审阅。真实纯索引验证使用 `git ls-files --stage` + `git cat-file --batch` 读取 285 个已暂存 blob，未复制同名工作区文件；复制目录最初没有原始 pair NPZ。恢复后六个 whole-file/physical/envelope hash 及 V1 流场比较都通过，随后完整双片验证通过。验证绑定当时索引快照；最终 Git tree 由 root 保存与公布，作者没有执行 Git mutation。

保留完整旧/新影片、旧/新三印作、全部状态、事件谱、冻结协议、原始数值/恢复证据、必要编码帧及运行代码。完成后仅删除 12 个重复 V3 分段 MP4，合计 13,647,613 bytes；其最终双片不重压缩、不改 SHA，段 JSON/CSV/log 保留。[保留记录](../evidence/v3/artifact-retention.json) 列有被删重复段的准确大小/哈希。损坏原电影和编辑小样属于忽略的 scratch，从不作为成品；原始中断证据仍在历史 recovery 文档及记录中。

[稳定 V3 payload manifest](../evidence/v3/release-payload.json) 绑定实际代码、冻结方法/谱、分片、媒体与数值证据，排除 `project.json`、README、owner report、iterations、reviewer 文档、动态状态、manifest 本身及其验证结果，避免发布/审查状态自引用。历史 `artifact-manifest.json` 保留为 V1 快照，不能再当作现版本的全树清单。最终全树身份由 root 的 Git tree 绑定。[范围说明](manifest-scope.md) 明确这些区别。

## 剩余限制与独立复验入口

作者最终重新核对 64 个历史文件和九个冻结生成源，全部保持既定字节；新包版本 3.0.0 只在九源之外更新版本标记。原 reviewer 报告、原始 source/checkpoint/media 未覆盖。`P16-CR-001` 仍是 **corrected by owner / pending independent recheck**。root 应把最终源和 payload manifest 交回原 reviewer，复测坏开度、合法事件侧状态、原 V1 兼容、真实 pair 继续、分片故障边界及完整双片，另做审美判断。

物理边界限于二维不可压、封闭滑移壁、抽象开门和被动染料；无自由液面/三维体积/真实颜料沉降，无校准材料单位。新方案仍有 limiter 耗散和 RT0 切向不连续；所记录 2.807 倍只是本次运行墙钟比。下一项有实质意义的改进应以同样预先冻结的解析输运和完整谱，比较连续、保持散度的更高阶细网格速度重建，分离切向阶跃与标量限制器造成的细纹，并用真实观看判断慢收束；当前未实现，不作为本版成绩。
