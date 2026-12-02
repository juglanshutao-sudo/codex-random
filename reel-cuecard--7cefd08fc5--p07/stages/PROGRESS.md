# 阶段记录

## V0 · 两种起点与过夜

先写失败条件（见 DESIGN），再运行 `python3 stages/v0/probe.py`。以 240 个单位的前卷、标记轨起点 6、绝对位置 54、画面起点 120 独立校验四个结果。实测全片 12 秒、源单位 168、跨 1 天、午夜后第 5 秒。原型仅接受数值，未读取实际播放清单。[输出](../evidence/v0.txt)

## V1 · 从播放清单到场记卡

cuecard.py 实现分数时间、剪辑和默认 scope、跨日、诊断。booth.py 和 booth.css 将同一结果转成可打印网页，并支撑本地选片和导出。标准模式隔离 marker trim，显式兼容模式独立处理轨道起点。V1 验证冻结时运行：

```sh
python3 verify.py
python3 capture.py /tmp/reel-capture
python3 cuecard.py examples/midnight.xml --start 23:59:53 --format json
```

8 项单元与 CLI 测试均通过。两种分辨率下完成选择文件、键盘生成、次日现场时间对照、实际下载 JSON、打印样式与无效时刻反馈。作者实际查看 1280×920 与 390×844 浏览器生成的全页图；桌面一行分别列出片中和现场时刻，手机标记逐条折行，次日标签位于其钟点下；缩到 390px 无横向溢出。独立审查待安排。[测试日志](../evidence/v1-tests.txt) [截图](../evidence/desktop.png)

V1 的差距是收件人换版时必须手工对照两份卷表。V3 候选是根据 scope、标签、源位置和重复项的歧义对比两个 CPL，直接标明之前已经录入的 cue 是否移动、消失或新出现。选择此方向可用真实改版样例和复算作为验收。
