# 迭代记录

## V0 · 字节及来源

目标是在时轴开发前建立真实三通道样本及交叉读入依据。保存 miniSEED 2 原件、许可登记、转换工具及重新封装的 miniSEED 3。EarthScope libmseed 对 29 条记录双侧解码并比较了 12,201 个整数。独立的 bitwise CRC 探针扫到文件终点 15,631 字节，29 项均与头部 CRC 一致。[先验目标](evidence/v0/plan.md) · [逐条转换日志](evidence/v0/libmseed.txt) · [探针结果](evidence/v0/probe.txt) · [核心文件指纹](evidence/v0/fingerprint.sha256)

## V1 · 覆盖追查

增加二进制流式建索引、多输入、UTC 有理数时间轴、跨日与已知正闰秒、分源排序和并集、事件证据与 JSON 输出。增加真实文件的五种可控改动。未扰动的三通道均发现 1 微秒正接缝，默认容差以 within_tolerance 标出；坏 CRC 独立定位到偏移 1078。核对官方二进制/JSON 参考对 12 个字段，七项验收测试通过，包含独立文件嵌套区间反例。验收命令为 sh demo/replay.sh。[终端原始输出](evidence/v1/replay.txt) · [实现和夹具指纹](evidence/v1/fingerprint.sha256)

V1 尚缺显式观察窗口、按 UTC 日剪裁的输出和海量记录的磁盘索引。仅核验头部覆盖，读入范围、内存占用及诸版本同列规则见 README。本次阶段冻结等待独立审查，后续更改将在对应版本记录。
