# P05 交接实操初审

独立评审员 /root/review_practical，未参与实现。项目 /workspace/lab-b91e/cut-audit--c345--p05。仅用 git archive 冻结提交 faa4f1cf3a67bd33edd263aad91860c47375780c，在 /tmp/p05-review-m8bxtkr2/cut-audit--c345--p05 运行。Linux x86_64，CPython 3.12.14。

## 交接核对

运行 python3 -B verify.py，各组通过。运行 python3 -B cut_audit.py evidence/upstream/25fps.edl --rate 25，四个镜头依次给出 161、200、86、49 帧，共 496，退出 0。核读固定版本上游原文，第四段出点 00:00:19:21 的独立换算为 19×25+21=496。换用 evidence/upstream/gap_test.edl 和 24fps，输出 [24,40)、[64,102) 两个缺口，退出 1。读了 records、interpret、coverage 以及整数时码换算。[上游四镜头原件](https://raw.githubusercontent.com/OpenTimelineIO/otio-cmx3600-adapter/4b02a6668b4ddb435bd6b8e7459e1dbd170938df/tests/sample_data/25fps.edl)

## 可重现的漏报

实际 OTIO 同一版 multi_audio.edl 在 AA 音轨行和片名之后使用独立的 AUD  3。将此格式夹在两条视频硬切之间，用 python3 -B cut_audit.py - --rate 24 读取下列标准输入。[上游多音轨原件](https://raw.githubusercontent.com/OpenTimelineIO/otio-cmx3600-adapter/4b02a6668b4ddb435bd6b8e7459e1dbd170938df/tests/sample_data/multi_audio.edl)

```text
TITLE: Picture layback
001 AX V C 00:00:00:00 00:00:01:00 00:00:00:00 00:00:01:00
002 AX AA C 00:00:00:00 00:00:02:00 00:00:00:00 00:00:02:00
* FROM CLIP NAME: AX
AUD  3
003 BP V C 00:00:00:00 00:00:01:00 00:00:01:12 00:00:02:12
```

实际跳过一次音频并输出一项 UNKNOWN_LINE，退出 1。画面第 24 至 35 帧没有覆盖，实际报告丢失此缺口。cut_audit.py 第 83–91 行把音频组的通道标注变成未知行；第 159–163 行据此清空画面连续段。异常已经被要求复核，但剪辑助理看到的是音轨标注，并得不到真正的断画时段。建议识别附属于已确认纯音频事件的上游 AUD 格式，并保留孤立、非法或含义不明行的原有屏障。同时测有缺口、无缺口两种画面交接。

## 判断

标准画面流程和 DF 样本工作。带此真实音轨扩展的混合清单仍漏报核心诊断，初审待修。V3 可增加直接指回原始音频扩展和相关画面行的可复现实例，并让交接人员从人读报告获得净覆盖、缺口及重复的汇总。商业 NLE 回套没有实测。
