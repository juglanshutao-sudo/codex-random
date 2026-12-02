# 实际需求与参照

2026-12-01 阅读了下列作者或制造商的一手材料。比较依据是公开说明、表格与算例。没有导入第三方源码、图片、网页或 PDF。

| 参照 | 阅读内容及直接证据 | 采用的方法与可检查差距 |
|---|---|---|
| Evan Lewis 的 [Ride The Gear Train](https://ridethegeartrain.com/) | 快速入门实际要求输入自有齿轮、机床、可接受误差及目标螺距，页面展示默认齿轮列和 0.8% 误差字段。 | 本工具支持有限数量和误差比较。它以用户算好的无量纲比值为输入，尚不能转换丝杠螺距或表达固定主轴齿轮与禁配轮组。可在输入模式中核查。 |
| James Stanley 的 [Clock Gear Train Calculator](https://incoherency.co.uk/blog/stories/clock-gear-train-calculator.html) | 作者描述为重复的设计计算写过 Perl 脚本，说明深度优先搜索、容差、CSV 和恒星时比值。 | 四轮固定为 49、51、79、82 齿，重算达成比 4029/4018。本文只比对该齿组，无法据此确认原作者关于 20 至 120 全齿数搜索的判断。工具允许固定实物库存，暂不接受可制造齿数区间。 |
| Matthias Wandel 的 [箱接榫夹具间距计算器](https://www.woodgears.ca/box_joint/spacing_calculator.html) | 原工具根据现有主副齿轮及丝杆每转位移、曲柄转数产生可用间距表。 | 本工具输出每级主动、从动的实物数量和转速比。无法从一个比值直接给出该夹具的间距，后者还取决于丝杆及手柄操作。 |

**需求判断。** 自有齿轮、误差和不同转动组合确实出现在这三套工具的实际入口或作者说明中。这是需求场景的直接公开证据。推断部分是小批量原型设计者愿意用离线 JSON/CSV 比较级数和误差，尚无用户访谈、采用数据或操作反馈。

## 数字输入的来源

* LittleMachineShop 商品 3938 的物料说明给出十种齿数和各自份数。只转录数字制成 `catalog-3938.json`。示例目标 127/100 和允许三级为本项目自选，并非商品推荐工况。[物料清单](https://littlemachineshop.com/products/change-gear-set-mini-lathe-metal)
* HiTorque 7×16 说明书第 39 页给出普通车削的 20、80、20、80 配置，并解释 B、C 共轴。它还说明有些表行包含惰轮和间隔件，超出本模型。四轮数字用于 `normal-turning.json`，理论减速比 16 由四个齿数计算。[制造商说明书](https://littlemachineshop.com/images/gallery/ug/5100%20mini%20lathe%20users%20guide.pdf#page=39)
* V. Ryan 的复合轮系习题列出 120→40、80→20；30 rpm 顺时针输入时，答案为 360 rpm 顺时针。独立发表的数值答案用于检验分子分母和方向。排名等价类可能给出另一种配对，端点转速可与作者答案直接对照。[算例所在页](https://technologystudent.com/pdf14/gears_drawings2.pdf#page=10)
* 恒星时的四个齿数和目标小数出自 Stanley 的文章，上表有链接。这是对文中数字的复算，并非对历史钟表结构的鉴定。

原文及插图的版权归各权利人。示例只收录数值事实及本项目撰写的标签。搜索器、测试、文字和导出实现均在本项目中编写。无需下载原材料即可运行示例。
