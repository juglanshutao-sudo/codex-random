# 迭代记录

## V0 · 字节及来源

目标是在时轴开发前建立真实三通道样本及交叉读入依据。保存 miniSEED 2 原件、许可登记、转换工具及重新封装的 miniSEED 3。EarthScope libmseed 对 29 条记录双侧解码并比较了 12,201 个整数。独立的 bitwise CRC 探针扫到文件终点 15,631 字节，29 项均与头部 CRC 一致。[先验目标](evidence/v0/plan.md) · [逐条转换日志](evidence/v0/libmseed.txt) · [探针结果](evidence/v0/probe.txt) · [核心文件指纹](evidence/v0/fingerprint.sha256)

## V1 · 覆盖追查

增加二进制流式建索引、多输入、UTC 有理数时间轴、跨日与已知正闰秒、分源排序和并集、事件证据与 JSON 输出。增加真实文件的五种可控改动。未扰动的三通道均发现 1 微秒正接缝，默认容差以 within_tolerance 标出；坏 CRC 独立定位到偏移 1078。核对官方二进制/JSON 参考对 12 个字段，七项验收测试通过，包含独立文件嵌套区间反例。验收命令为 sh demo/replay.sh。[终端原始输出](evidence/v1/replay.txt) · [实现和夹具指纹](evidence/v1/fingerprint.sha256)

V1 尚缺显式观察窗口、按 UTC 日剪裁的输出和海量记录的磁盘索引。仅核验头部覆盖，读入范围、内存占用及诸版本同列规则见 README。本次阶段冻结等待独立审查，后续更改将在对应版本记录。

## V2 · 修复独立审查触发的两个问题

V1 冻结提交 48909a1decf4d1664edeee9b382e41688d61d59a，评审人为 /root/field_review。作者在原程序上重跑同一评审探针，4 字节 int32 声明 1,200 样本时被接受，10 ns 嵌套区间被报为超过 1,000 ns 的 overlap。两项新增回归测试在 V1 失败。[V1 重现](evidence/v2/reproduced-v1.txt) · [修复前测试](evidence/v2/regression-red.txt)

对 FDSN 编码 1、3、4、5，根据 2、4、4、8 字节宽度记录可容纳的样本上限，声明超过容量时留存索引、CRC、容量和偏移，排除整条记录。压缩记录的 payload_check 为 header_only。按两段实际交集确定负偏差，容差内保留纳秒证据，重叠、缺口均给出可重算的判定量。上述坏样本现返回 1、可信覆盖为空，嵌套样本报告 within_tolerance，signed_delta_ns 为 -10。零、恰等、超出阈值及正确长度的定宽对照已纳入测试。真实 Steim 文件仍有 29 条，九项测试全部通过。[修复后相同探针](evidence/v2/probe-after.txt) · [全量运行](evidence/v2/regression-green.txt)

重放项目内的最小反例用 `python3 -m unittest discover -s tests -p test_review.py -v`。若同时具备发布批次的独立探针，在项目根目录运行 `python3 ../_lab/batches/20261202-55ca865826/reviews/P05/product/probe.py /tmp/p05-reviewed`。V2 仍按实收记录跨度统计，待 V3 加入独立于实收范围的观察窗口。

## V3 · 指定观察窗口的 UTC 日档

对照 MUSTANG 日首日尾定义，新增半开 --window、额外期待源、每日覆盖 CSV、未覆盖区间 CSV 和逐区间含偏移的 JSON。日内保留真实的 1 微秒未覆盖，按已知闰秒计算整日与局部日分母，完全缺失的指定通道也输出日表。自检覆盖跨日、坏 CRC、重复、乱序、分数采样周期、窗口半开边缘和 86,401 秒正闰秒日。

执行 `python3 demo/day_handoff.py demo/v3` 生成并重开两个 CSV 与完整 JSON，用 libmseed 原始解码日志独立枚举 12,201 个样本区间。六个通道-日期结果全部逐纳秒对齐，并成功从 12 处引用重新定位字节。坏 CRC 样本的新增未覆盖为 20.55 秒，两侧偏移 539、1617。十三项测试通过。V1、V2 阶段证据保留。[日档输出](demo/v3/daily.csv) · [核对命令原始结果](evidence/v3/reopened.txt) · [回归日志](evidence/v3/tests.txt)

规模受记录级内存索引和输出的通道×日期行数限制。日档分母由用户指定，完全未送达的预期通道需要用户提供标识。历史正闰秒表仍需要随着未来公告更新。作者已完成重放，独立复验由批次评审组织。
