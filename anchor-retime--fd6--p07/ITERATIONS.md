# 开发记录

## V0 · 2026-12-02 UTC

在编写字幕解析器前执行 `python3 evidence/probe.py`。实验按剪辑决定从一秒片头、7.5 秒慢放和随后的 3 秒正常播放独立算出旧 9 秒对应新版 11.5 秒，将该锚点保留为核对点。第一锚点的固定偏移误差为 −1500 ms，首末点的全局直线误差为 −375 ms，分段插值误差为 0。本样例由明确的分段变速设计，不能据此估计自然素材上的平均误差。[可执行探针](evidence/probe.py) · [原始结果](evidence/probe.csv)

## V1 · 2026-12-02 UTC

实现 `check` 和 `apply` 共用的校验、整数比映射、字段替换、覆盖区间计数及原子输出。使用三个锚点处理四条原创字幕，实际读取输出，检查跨段、重叠、共享端点和四个逐词时标。把失败映射应用到已有的副本，退出码为 2，旧输出的哈希保持相同。[字幕结果](evidence/river-release.vtt) · [分段与逐条结果](evidence/retiming.json) · [失败记录](evidence/recovery.json)

`python3 -m unittest -v` 的 13 项测试通过。包含 3,200 次大数偏移的 Decimal 随机交叉检查、逐字段字节比较、锚点外三种策略、负时间和已有文件保护。`ffprobe` 读出四个时长为 4.5、5.1、2.5、1.5 秒的包。用本机 Chromium 通过 Playwright 原生 TextTrack 再读源和目标字幕，解析出四个预期的逐词节点。直接运行系统 Chromium 的 dump-dom 在初次环境配置下超时，随后改用 Playwright 驱动并等待轨道 load 事件。[测试清单](evidence/tests.txt) · [原生浏览器验收](evidence/browser.json)

V1 目前能证明每个锚点的数学对应和文件保真。编辑师需自行在未参与拟合的位置核对误差，独立评审后可据反馈优先加强这项交付核查。等待冻结快照的独立审查。
