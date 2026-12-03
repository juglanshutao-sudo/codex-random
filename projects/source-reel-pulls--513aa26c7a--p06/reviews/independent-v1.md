# P06 源卷抽条簿 · V1 独立审查

批次 20261202-513aa26c7a，审查任务 /root/practical，被审提交 `3f215186c8ae5312d52afbd70145a943fbd147af`。从该提交导出项目，在 Linux x86_64、Python 3.12.14 运行。核对 briefs/P06.json、README、pull.py 的 read_edl/calculate/主程序、timecode.py、spans.py 与实际导出。

## 缺陷：静帧可能被交付为完整的等速剪辑

在合法的两条直切事件后，为第二条附加 `* * FREEZE FRAME`。read_edl 遇到星号就跳过，工具以 exit 0 输出 ready，第二条仍有 full 状态，相对切点为 [6,11)。OpenTimelineIO 的 CMX3600 写出器使用这种注记，并将其识别为 freeze_frame。若上游只保留该标记，回剪助理就会收到五个前进帧的指令。产品原承诺要求逐行诊断不支持的时序效果。验收需覆盖此标记独立出现、与 M2 共现和前一事件有普通注释三种情形；应标明事件和行号，停止交付该事件的等速回剪映射，返回 incomplete，其余普通星号注释与可解析事件仍可使用。[OTIO CMX3600 读写实现](https://github.com/OpenTimelineIO/otio-cmx3600-adapter/blob/main/src/otio_cmx3600_adapter/cmx_3600.py)

## 通过范围与深化

独立按时序列举第一个掉帧分钟边界实际能存在的帧号，制作两条各五帧、源区间部分重叠、记录时间线相隔五分钟的剪辑。关掉编辑器后重开 3 张 CSV 和汇总表。实际抽取 14 帧，比逐条复制少 8 帧，两个相对入出点对照帧号表均还原原剪辑。非法 DF 帧号或 M2 均返回 1，已有导出路径返回 2，原结果仍可重开。作者 6 个测试通过，小模型重演 2,024 种请求。

额外尝试将第二条记录移动至与第一条重叠两帧。源卷用量未变，状态仍为 ready。若向接收方承诺“单视频轨直切可回剪”，宜把此情况报告为记录轨冲突，或明确 ready 仅保证逐条源片覆盖。应保留相邻切点、合法空隙、不同位置重复使用同一源片。本轮使用合成 EDL 和源卷库存，未联调采集设备。

## 复跑与证据

```sh
python3 -B evidence/v0.py
python3 -B verify.py
python3 -B reviews/probe-practical.py
```

[独立 EDL、库存和重开断言](probe-practical.py) · [实际输出及 CSV 摘要](probe-practical.txt) · [作者测试重跑](replay-practical.txt)
