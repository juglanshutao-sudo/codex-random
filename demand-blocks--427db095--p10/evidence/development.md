# 需求与立项记录

2026-12-02，P10。对象是拿到 Green Button 导出、要和设备启停日志核对账单峰值的商户。人工替代流程是选读数类型、转倍率、按合同时间边界分组、检查缺读后再去原表找当时有哪些负荷。可观察的改善指标为能否重现同一窗口值、找到其原始记录、发现不完整窗口。下列材料支撑该场景；本项目没有开展商户访谈或节时测量。

| 实际参照（均于 2026-12-02 阅读） | 查阅内容及能做到的事 | 为本项目留下的问题 |
|---|---|---|
| [Alberta UCA 小企业需量电表](https://ucahelps.alberta.ca/small-business/electricity/understanding-small-business-demand-meters/) | 阅读 Peak Demand 模式和 How demand meters operate，文中区分累计电量与 15/30 分钟持续平均需量，并展示有些公司用 kVA。 | 从文件给出可复核峰时和原始读数，只计算已明示的固定 kW 计量口径。 |
| [Green Button Alliance 倍率](https://www.greenbuttonalliance.org/poweroftenmultiplier) | 对照整数 value、Wh 代码 72、倍率枚举及增量能量 ReadingType 的 XML 例子。 | 需把每个 MeterReading 匹配至正确元数据并完整覆盖窗口才能得到 kW。 |
| [OpenESPI Developer Guide](https://greenbuttonalliance.github.io/OpenESPI-GreenButton-API-Documentation/) | 阅读 Relationships、MeterReading、IntervalBlock 示例，核对 self/up/related 对资源及集合的指向。 | 提供结构及关联范例，需要实现跨源块归并、重叠诊断与并列排名。 |
| [Green Button 示例库](https://green-button.github.io/samples/) | 实际下载并解析九日测试文件和商业楼 #1，前者带 Apache 许可，后者标明匿名 CSV 来源和版权。 | 两类数据分别覆盖可分发的端到端演示、带源声明异常的真实商业核验。 |

设计难点是同一文件内多个表共享类型、增量单位混杂，以及表面读数总时长相等却仍有重叠和缺口。取舍为指定单表和固定 UTC 块界，保留源值，执行本地离线 CLI；按账单计费及滑窗留在范围外。承诺及验收是四条 15 分钟记录并成两个 30 分钟块，第二表不污染峰值，缺读不能变为零，平峰全部显示，跨日、跨界和无完整窗口有可追踪结果。

## 各轮实测

V0 先以整数秒手算断言建立基线，含顺序、缺读及跨界三种结果。重放 `python3 evidence/v0.py`，见 [原始输出](v0-output.txt)。该阶段只用一表整数 Wh。

V1 添加 Atom 资源图、类型校验和倍率换算、固定块的时间覆盖判断、追溯 JSON 和 CLI。运行 `python3 -B test_demand.py` 的[端到端记录](v1-tests.txt)包含错单位与方向、多表乱序、零峰并列、整块缺读和时区等价输入。在[九日公共文件](public-nine-days.json)和[商业年度文件](commercial-year.json)上用 check_sample.py 的独立等步长判据逐窗交叉核对。后者实测暴露末条越出源声明的情况，现以 outside_source_interval 定位影响窗口。V1 交付时等候独立意见，质量代码、批次间读数修订和滑动窗口不属于此轮覆盖。

九日原文件 SHA-256 为 18e54b8b1ebdfa2f249a97ee602362ca95ba8dd0d030cba236c39e945259c7fb。[原始下载](https://s3-us-west-2.amazonaws.com/technical.greenbuttonalliance.org/library/sample-data/TestGBDataHourlyNineDaysBinnedDaily.xml)。商业原文件 SHA-256 为 8780bf959bb099d41de256dfee579364fd478ad0f78f905a1f58d331cdad2432。[原始下载](https://s3-us-west-2.amazonaws.com/technical.greenbuttonalliance.org/library/sample-data/cc_customer_11.xml)。代码和手算样例为本项目编写。样本内 stylesheet 是源文件的历史浏览提示，运行命令无需它。
