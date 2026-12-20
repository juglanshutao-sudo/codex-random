# Fairy 交接 · FDEEP-E4635F3D-P05-R1

项目为 20261202-e4635f3d / P05 / 整卷同底。隔离分支为 `fdeep/e4635f3d-p05-r1`，起点为 `2cb25abb990d5c673b575d37a2c48078cc350a00`，原项目目录树为 `5561690dc5d58613ac973a720a37e9caf4b2138c`。本单工作目录为 `roll-base--e4635f3d--p05/`。

## 冻结版本与签发

两位评审均从 Git 冻结提交 `d2910be2950cdccb1ad1dc2e188c3e6bbd2ec07a` 解包，受审 P05 目录树为 `1597eee806c6aae85e172216798a11796cd5ecbe`。程序修复提交为 `e171f13982eb4cc41f4d932457717a0f3388976a`。后继交接提交仅补入评审回执及项目说明。工单状态为隔离分支已复验，交 Fairy 整合。

| 独立任务 | 已验内容 | 回执 |
|---|---|---|
| /root/bench | 九份原始相机文件独立解码，真实取样、走卷、原图坐标、回退和重新导出 | [真实同卷终验](independent/real-review.md) · [逐帧数据](independent/real-summary.json) |
| /root/rollreview | 独立模拟真值、原版与新配方、不可读旁路与可追踪恢复 | [故障与兼容终验](independent/fault-review.md) · [机器摘要](independent/fault-summary.json) |

## 从真实底片开始

打开[三帧接触表](run/proof/contact.jpg)，可见谷仓、向日葵和剑兰。打开[第 18 帧手工试调](run/frame-18-trial.jpg)，可看到蓝通道白端越界的位置。三个输入由同卷九次分色 RAW 曝光重建，随附的线性 RGB16 TIFF 可离线使用。[原始照片、授权与下载摘要](gold200/SOURCE.md) · [完整走卷记录](run/README.md)

在项目目录安装 `requirements.txt` 的依赖，输出参数使用新目录。前两行分别用于重开交付配方，以及从线性输入重做片基与近中性取样、锁定、异常定位、手工回退、旁路和恢复。第三、四行覆盖仓库中既有配方与损坏校准记录。

```sh
python -B rollbase.py export workorder/run/proof/recipe.json reopened-roll
python -B workorder/real_workflow.py real-roll-run
python -B verify.py
python -B verify_recipe.py
```

## 变化前后

| 场景 | 指定基线实测 | R1 行为 |
|---|---|---|
| 已锁配方增益被改，或只剩单通道增益 | 导出成功，四张独立模拟底片的正片全部改变 | 校准记录与设置一并检查。旧格式取样从原 TIFF 回算，校准记录不一致时拒绝导出，已有交付保留。 |
| 第三帧已旁路，之后其 TIFF 丢失、内容改变或数据条损坏 | 其余三帧也无法导出，损坏压缩数据会出现解码异常栈 | 明确旁路后导出可读帧。缺失、摘要不符、无法解码三种情况分别记录；该格保留位置和恢复提示，未测数据留空。启用状态的坏帧仍阻止交付不完整正片。 |
| 裁切后异常的首个位置 | 旧版已有原图坐标 | 真实同卷重算全卷 17 个非零标志条目并核对掩码。第 18 帧裁切原点 (35,18)，B 通道首个越白点来自输入 TIFF 的 (603,52)，在裁后为 (568,34)。 |
| 单帧手工回退、重开交付配方 | 旧版已有单张真实照片和内置三帧演练 | 新的真实同卷试验中，第 18 帧跨度从 1.4 改至 1.8 OD 后 B 越白点由 1,435 降为 0。第 13、17 帧的正片逐字节不变，回退后整套交付恢复。 |

第 17 帧完好，B 通道有 54,385 个像素映到输出黑端，实际选作人工旁路。另用其临时副本注入截断故障，保存输入指纹、观测指纹和隔离原因。恢复原始文件后可解除旁路、重新锁定并恢复整卷。[故障接触表](run/isolation-contact.jpg) · [逐帧诊断](run/isolation-report.json) · [命令与校验值](run/result.json)

## 独立复验入口

下列对照从指定 Git 基线取出原版命令，以全新目录运行独立构造的四张线性 TIFF，逐案例比较原版与当前版。另有[五帧片边污染控制](synthetic/README.md)可检查更换核查区后的帧级隔离。模拟输入与真实照片分别保留来源与结果。

```sh
base_dir=$(mktemp -d)
git show 2cb25abb990d5c673b575d37a2c48078cc350a00:roll-base--e4635f3d--p05/rollbase.py > "$base_dir/rollbase.py"
python -B workorder/independent/verify_independent.py --baseline "$base_dir/rollbase.py" --candidate ./rollbase.py --out "$base_dir/results"
```

如已下载作者的原始 ZIP，另安装 `rawpy==0.28.0`，可以只读重建九份 ARW 并比较每个通道元素。命令的第一个参数为 ZIP 的本地路径。[数据下载与版本](gold200/SOURCE.md)

```sh
python -B workorder/independent/audit_gold200.py gold200-dataset-2026-10-14.zip workorder/gold200/workflow.json > independent-gold.json
```

## 测量边界

同卷样本覆盖三个不同画格。分色曝光时长不同，重建以独立顶边校正各通道扫描曝光；这种归一也会消去该区的均匀片基变化。左右片基和第三处检查区均与曝光参照区分离。近中性取样使用第 13 帧的浅灰外墙，缺少色卡、光源和相机色度表征。原版三帧挑片均有 CHECK；手工放宽密度跨度改变该帧的明暗，不能据此推断颜色更接近实物。校准摘要用于检测意外损坏，不能认证配方作者。
