# 实用软件候选的需求与能力参照

2026-12-01 UTC，由 /root/discovery 查询并阅读以下一手文档。每项写明文献支持的已有行为和需由本批自己验证的推断。没有访谈、实测竞品或市场规模调查。最初考虑的 PO 占位符审计与 WebVTT 重映射在共享查重时由批次负责人发现撞题，下表已替换。

## TZif 转场审计，面向运行时、打包与时区数据维护者

直接依据：RFC 9636 附录 A 列举了读者跳过权威块、忽略未来规则等真实互操作问题。一个系统可通过 TZPATH 使用发行版的时区文件或退回 tzdata 包；部署之间行为有差异时，文件字节和选用来源是可核查的证据。推断：提取明确存储的转场、区分显式表与表后规则并提供机器可比较的审计清单，能减少靠当前墙钟输出推测文件内容的步骤。输入为本地 TZif，输出至少区分版本、区间、UTC 转场与前后偏移。价值为可复核的系统诊断。

|参照|观察与具体对照|
|---|---|
|[IETF RFC 9636](https://www.rfc-editor.org/rfc/rfc9636.html)|V2+ 同时含兼容块、权威块及 footer；截断边界与闰秒有特殊语义。以规范附录中的互操作问题设计失败用例。|
|[IANA tz 的 zdump](https://github.com/eggert/tz/blob/main/zdump.8)|可输出给定时区在指定时段内的转换。用系统安装的真实文件核对时间边界、前后偏移。|
|[CPython zoneinfo](https://docs.python.org/3/library/zoneinfo.html)|读取系统数据及文件对象，含 fold 语义；选择回拨时刻两侧交叉核对本地时间。|

难点包括二进制计数与索引界限，以及区别保存在有限转场表中的事实与依赖 footer 推导的未来。最大不确定性是系统 tzdata 的版本及是否包含截断或 v4 闰秒文件。验收用真实 UTC 固定区、半小时 DST 区、跨日期线区及手工构造的坏索引、截断文件；不支持的未来外推应指明范围。条件为持有合法 TZif 样本，以及独立解码器或 zdump 作为对照。与 iCalendar 工具的差异在于字节级诊断时区规则，不处理任何日历事件。

## GPX 轨迹脱敏切分，面向公开分享路线的运动记录者

直接依据：Strava 的隐私工作流让运动员隐藏地址或活动起终点。GPSBabel 的 radius 排除模式可删除中心附近的点，gpxpy 的示例区分轨迹、段和点。推断：需要交付独立 GPX 文件的分享者可以用本地转换，在导出时把可识别的位置、日志和扩展一起纳入检查。输入为自有 GPX 与明确区域，输出为分段且尽量少带个人字段的 GPX。价值为文件控制，不承诺匿名。

|参照|观察与具体对照|
|---|---|
|[Strava 地图可见性](https://partners.strava.com/pb/resources/managing-the-visibility-of-your-data-on-strava)|区分敏感地址和任意起终点。提供可观察的运动记录分享情境；此文说明的是平台地图展示。|
|[GPSBabel radius](https://www.gpsbabel.org/htmldoc-development/filter_radius.html)|exclude 反转保留集合，nosort 涉及点序；项目应验证保留点顺序，并独立验证线段。|
|[gpxpy](https://github.com/tkrajina/gpxpy)|分层读写 track、segment、point，支持 GPX 1.0/1.1 和扩展；验证输出文件可被独立解析。|

难点在于两个保留点间的连线可能穿越禁区，以及 XML 的元数据、路点、扩展和时间能独立携带位置或身份。最大不确定性是客户端怎样连接不同段。构造两端在外、中间穿圆、重复进出和输入已分段的测试；用独立解码器枚举所有输出段内的边，并搜索埋入样例的私密字符串。条件为明确几何模型、单位、输入范围和合成轨迹，不能发布真实住址。

## iCalendar 匿名忙闲区间，面向跨团队约时间的日历所有者

直接依据：Google Calendar 有“仅显示空闲/忙碌并隐藏详情”的共享等级，RFC 5545 定义了 VFREEBUSY。推断：只需交付指定窗口、没有同一日历账号的协作者，也能用去标识且有限期的文件完成此类交接。输入为有界日历事件和发布窗口；输出为经过并集、裁切的 UTC 忙碌区间。不做排班、最优会面点或空闲候选排名。价值为最小化共享数据。

|参照|观察与具体对照|
|---|---|
|[Google Calendar 访问等级](https://support.google.com/calendar/answer/15716974?hl=en)|仅披露忙闲的用户目标已有真实产品工作流。将“看不到事件标题与参与者”变成导出断言。|
|[RFC 5545](https://www.rfc-editor.org/rfc/rfc5545.html)|VFREEBUSY 中用明确时段表达忙闲；TRANSPARENT 事件不阻塞忙闲。依据规范检查输出必需字段及 UTC。|
|[ICAL.js 常用流程](https://github.com/kewisch/ical.js/wiki/Common-Use-Cases)|RRULE 到具体 occurrence 需要专门的展开流程。实现若只接受显式实例，应发现并拒绝其他语义，避免漏报占用。|

难点为事件嵌套、续行与透明/取消语义，以及严格白名单序列化和未知语义的失败关闭。最大不确定性是浮动时间、自定义时区或重复例外能否明确解释。测试应包括跨界重叠和相邻区间、私密 canary、未知语义、重新读取导出、失败路径上的旧文件保护及 stderr 泄露检查。需要脱敏示例、UTC 转换及事件边界测试。不得把忙闲本身描述为无法反推活动。

## Unix ar 成员清单与逐实例提取，面向构建产物与静态库维护者

直接依据：LLVM ar 提供 N 修饰符以选择同名成员的某次出现；Go pack 的 r 操作即使同名也会追加；GNU ar 手册解释重复成员的提取与列出。推断：能够一次产生按物理序号、偏移与名称索引且可验证内容的提取目录，可避免反复指定第几次出现及同名覆盖。输入为普通自包含 ar 文件；输出为成员清单、每次出现对应的文件与校验值。

|参照|观察与具体对照|
|---|---|
|[GNU binutils ar](https://sourceware.org/binutils/docs/binutils/ar-cmdline.html)|t 与 x 提供清单和提取，N 针对同名实例；可用普通 ar 工具生成交叉核对样本。|
|[LLVM llvm-ar](https://www.llvm.org/docs/CommandGuide/llvm-ar.html)|多类 archive 格式，O 可显示成员偏移，N 可选择指定实例。用可用的 GNU/BSD 写出器测试长名和奇数字节 padding。|
|[Go tool pack](https://go.dev/src/cmd/pack/doc.go)|文档解释 r 保留已有同名成员，给出了重复成员产生背景。|

难点包括 GNU 名称表和 BSD 扩展名对内容偏移的影响，以及重复、非 UTF-8 或带路径的名字怎样忠实进入清单且不会覆盖输出。最大不确定性是薄归档、符号索引或不常见方言。构造碰撞内容不同的同名成员并逐件算哈希；覆盖长名、奇数长度、截断及薄归档。环境需普通 ar、独立读者和临时目录。与通用压缩包浏览器的差异是可追溯到同名目标文件的物理实例。

## 两个机制独立的备选

* **CD 音轨边界核账。** 音频归档者给入 CUE 与同盘 PCM，获得每条 INDEX 和 pregap 对应的精确样本段、拼接复原结果、完整性告警。难点为 75 帧/秒至 PCM 样本的精确换算，以及理清 INDEX 00/01 的归属。最大不确定性是多文件及非 CD 采样率语义。用已知长度的合成盘和坏索引验证切片重拼逐样本一致；需要 PCM 样例与独立元数据读者。价值为音频档案完整性。[FLAC metaflac](https://xiph.org/flac/documentation_tools_metaflac.html) · [Python wave](https://docs.python.org/3/library/wave.html)
* **Cargo 离线供应目录预检。** 维护离线构建镜像的人给入 vendored source 与锁文件，得到可定位到具体 crate 文件的缺失、偏离摘要及多版本覆盖报告。难点为相同包名不同来源或版本的匹配，以及区分缺失、意外新增和字节偏离。最大不确定性是 path/git 源与目录布局。用小型已 vendor 工作区的离线 build 当基准，对删、改、双版本样例验收；需要 Cargo 和可发布的样例。价值为恢复离线构建，不延伸为依赖恶意检测。[Cargo vendor](https://doc.rust-lang.org/cargo/commands/cargo-vendor.html)

历史及同时在研的最终差异由批次主智能体在共同登记最新基线上比较；本文中的方案与测试是立项建议。
