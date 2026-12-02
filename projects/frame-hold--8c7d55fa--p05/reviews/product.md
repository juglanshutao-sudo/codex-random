# P05 补帧交接单独立产品评审

**裁决：通过。** 任务 `20261201-8c7d55fa-P05`，版本 `V3-author`，冻结提交 `7d12f64f1f3e9fc803f3b6293674a8f21badf4dd`。独立审查者 `/root/research_question`，2026-12-02 UTC。审查前以 `git ls-tree -r` 确定冻结文件列表，重算该项目 25 个文件的 Git blob ID，全部与冻结树一致。命令在 `/tmp/cedar-question-9apbMn/projects` 下相应项目的临时副本运行，工作环境为 Linux 6.18.64 x86_64、CPython 3.12.14。

## 正常交付与复核

在项目副本执行 `python3 -B -m unittest -v`，11 项通过。`python3 -B prove_shot.py` 将四张单独的程序绘制 PNG 实际导成八帧；FFmpeg 7.1.5 的 image2 解码 RGB24，逐帧像素摘要与源帧一致，1001 与 1002 的 MD5 均为 aadc9a8966862056b2e318cb30d401ab，1003–1006 均为 b99a95f634a366c42f0260d0970fb28c。

另复制 `examples/shot014` 为临时 `shots`，在其父目录以项目脚本绝对路径依次运行以下命令。

```sh
python -B framehold.py audit shots 'sh014_v03.beauty.%04d.png' 1001:1008 --json
python -B framehold.py plan shots 'sh014_v03.beauty.%04d.png' 1001:1008 plan --hold --map 1003=1004
python -B framehold.py apply plan shots cut
python -B framehold.py verify cut
```

audit 返回 3 并列出 1002–1003、1005–1006 两段缺口。计划、导出、复核各返回 0。独立直接读取输出文件字节，八个原帧来源依次为 1001、1001、1004、1004、1004、1004、1007、1008，均与计划一致。

## 失败与恢复

对相同目标重跑 apply 返回 2，已有交付可继续核验。用原图 1008 的副本模拟素材部门补交 1005，`reconcile cut shots --json` 返回 3，recovered 为 1005，需复核 1005–1006，1003 的人工指定未被更改。旧计划向新路径 stale 发布时因源图集合变化返回 2，目标不存在。仅替换 cut 中 1006 的图像字节又做 verify，明确指出 1006 摘要错误，返回 2。阅读 scan、build_plan、apply_plan、publish_dir、verify 与 reconcile 后核对了同卷排他发布、原图与替身映射、源目录前后快照和下游保持链的作用；11 项测试亦覆盖两个并发写入者以及开头缺帧。

## 样例与来源

实际提问确有按步长 3 渲染、在原时间位置安放 1/3/5 帧的需求。项目提供的四张 PNG 和脚本生成图样归属明确，实际实现的是临时保持与人工指定，没有测量艺术补帧质量。核验环境限 Linux 本地文件系统、PNG 及 FFmpeg。本次未在 Windows、macOS、共享盘或剪辑软件中导入。[Blender 提问](https://blender.stackexchange.com/questions/75122/rendering-only-missing-frames-on-animation) · [FFmpeg image2](https://ffmpeg.org/ffmpeg-formats.html#image2-1)

