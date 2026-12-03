# 两个去重后的备用方向

以下均是基于公开实际案例作出的产品推断。原拟的管弦乐分谱翻页（Turn Rest）与舞台 DMX 分配（universe-patch）在登记库已有直接近邻，已淘汰。

## 5. 科考船采水瓶误触发调查记录

**实际需求。** 英国海洋数据中心的 CD91B 航次记录写明，触发命令往往显示“误触发”，但有些瓶实际上关闭了；团队把甲板草记、盐度和颠倒温度计证据按下放逐一比对。另一航次保留了已确认和未确认的全部触发记录，后续重新对应实体瓶。[BODC 逐次排查实例](https://www.bodc.ac.uk/data/documents/series/847998/) · [CCHDO 航次报告](https://cchdo.ucsd.edu/data/9839/ao94do.pdf#page=27)

**三个成果参照。** Sea-Bird 的 Bottle Summary 文档区分触发次序和物理瓶号；CCHDO 要求按 BTLNBR 区分瓶体质量标志并区分测量值标志；BODC 的 CD91B 逐次分析展示了误报及需要人工判断的证据。[Sea-Bird 厂商说明](https://www.seabird.com/faqs/2003) · [CCHDO 提交要求与编码](https://learning.cchdo.io/submitting_data/detailed_guide) · [BODC 调查记录](https://www.bodc.ac.uk/data/documents/series/847962/)

**产品推断与 I/O。** 航次数据经理交入单次 cast 的触发事件 CSV（序号、时刻、压力、返回状态）、预装瓶位、甲板回收和实际取样日志及可选的独立温度读数。按被明确记录的瓶位与锚定事件，计算所有保持顺序的触发—回收候选关系，允许漏触发、重复命令、遗漏回收以及空瓶。逐个列出唯一位置与有替代解释的局部区间，人工确认后输出“触发事件→物理瓶→子样”的来源键、待审瓶列表及建议的瓶级 WOCE 标志/依据。盐度、温度差值与原备注用于复核；不得把数值最近解释自动定为真。

**两个难点。** ① 触发事件可能比回收瓶多，双份速记可能错位；无法根据行号把全套样品后移一格。② 漏水、闭合在错误压力、未收到确认分别影响不同测定，需分清设备标志和分析物标志，人工决定哪些分析报告要订正。组件仅处理已导出事件，不能控制采水器，也不宣称从记录推知实际闭合的瞬间。

**验收。** 一次无确认但甲板及独立温度相符的操作保留为可确认的候选；相同压力下两次触发、仅一瓶回收，应输出两种候选；删除中间命令后，已显式绑定的后部瓶不随行号平移。用 BODC 文中可手工判定的小段重新构建，核对每个排除理由；无候选时保留原数据并列缺口。检索登记中的 CTD/采水/Niskin/温盐深未见同类。邻近井水位订正处理连续/定期读数，不能推断甲板确认关系。

## 6. 掩星相机时间戳的曝光校准交接

**实际需求。** SEXTA 论文用光学时标核对相机，给出视频时标较实际曝光迟 40 ms 的具体设备实例，也报告不同曝光设置会改变帧场的重叠。IOTA/新西兰皇家天文会观测手册要求在消失/复现附近记录帧号与插入时标，以便辨识掉帧。这证明相机时间字段的含义会实质改变观测解释。[SEXTА 实验](https://www.cambridge.org/core/journals/publications-of-the-astronomical-society-of-australia/article/verifying-timestamps-of-occultation-observation-systems/F71907D2D928CE75150FA8E629D8A126) · [视频观测手册](https://iota-es.de/guidelines/RASNZ_VideoOccManual_V1_2.pdf#page=122)

**三个成果参照。** SEXTA 独立显示曝光时间与相机时间戳的差异；StampOfApproval 是可供实验者核对时钟和相机的开放硬件；PyMovie 提取视频内时标及光度，可提供上游文件。软件工作面在设备校准的适用范围及跨观测交接，使用已经记录的校准结果。[SEXTА 论文](https://www.cambridge.org/core/journals/publications-of-the-astronomical-society-of-australia/article/verifying-timestamps-of-occultation-observation-systems/F71907D2D928CE75150FA8E629D8A126) · [StampOfApproval](https://github.com/ChasinSpin/StampOfApproval) · [IOTA 的 PyMovie 说明](https://occultations.org/observing/software/pymovie/)

**产品推断与 I/O。** 多站观测负责人接收各台提供的光学计时实验 CSV（帧 ID、设备标刻、曝光长、已解码外部参考曝光时窗、不确定度、设备/采集模式）和科学观测帧表。把明确指明为曝光起/中/末的时标转到同一参考端点，拟合受约束的固定延迟，必要时在时间相距足够远的校准点上估计线性漂移。按设备/视频模式绑定版本化校准；生成每帧的可信曝光区间、时间游移残差和事件前后相邻帧可约束的时窗。原始时标永远可见，漏帧间隙用独立空档表表达。产品面向设备级时间校准的传递，不估计星体轮廓或由光度自动定位事件。

**两个难点。** ① 如果每次曝光都一样长，“录在帧末”与“一个固定偏移”可能不能独立辨认；记录时标定义或用至少两种曝光时长约束，无法区分时保留等价解释。② 同一硬件不同采集设置或行位置可能改变时延，漂移斜率需足够分离的已知时标，不能跨切换/时钟复位盲目套用。首版只手收同模式全局快门及手工解码的外部校准；滚动快门必须有经测量的行时延才能换算，否则置未支持。

**验收。** 合成 20 ms 曝光以末端标记，另加 +40 ms 仪器延迟，校正到曝光起点时应减共 60 ms；在第 8、10 帧之间删去 9，输出真实空档；同一时钟值回跳后不得跨越回跳拟合；同一设置的重复标定必须能在误差界内恢复同一曝光。与 SEXTA 已发设备例做符号检查。登记近邻 exposure-weights 汇总已知观测窗口，Aperture Card 从 FITS 求光通量，Minor Planet Desk 读位置记录，均不解释相机时标与实际曝光的差值。
