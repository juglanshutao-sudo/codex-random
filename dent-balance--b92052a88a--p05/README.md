# 穿筘配线单

把目标经密和工作室里现有的筘变成可带到织机旁的施工单。先在项目目录运行公开读者问题的例子，比较 10 齿和 12 齿的筘如何达到每英寸 16 根经线。

```sh
python dent.py examples/studio-16.json
```

两把筘都精确达到 16 EPI。12 齿筘的完整穿法每 3 齿重复，10 齿筘每 5 齿重复。因此 12 齿排在前面。此例设有 120 个可用齿位，向右数第 55 齿穿第 1 根经线，第 56 齿穿第 2、3 根。完整表见 [施工单](evidence/studio-sheet.txt)。术语“齿位”均指可以穿线的筘隙。

## 自己的经线和筘

复制 [工作单](examples/studio-16.json)，修改经线总数、目标经密和手上每把筘的资料。也可以从这份最小工作单开始：

```json
{
  "ends": 119,
  "target": {"value": "8.5", "unit": "ends/cm"},
  "reeds": [{
    "name": "studio-50",
    "density": "50",
    "unit": "dents/10cm",
    "width": {"value": "20.2", "unit": "cm"},
    "max_per_dent": 2
  }]
}
```

将它另存为 `warp.json`。宽度用 `cm` 或 `in`，也可以把整个 `width` 字段换成 `"usable_dents": 101`。宽度应当是可用的织造宽度，程序取可以容纳的完整齿位数。目标经密接受 `ends/cm` 或 `ends/in`。筘密度接受每英寸 `dents/in` 或每 **10 厘米** `dents/10cm`。字符串分数如 `"17/2"` 与十进制都按精确数计算。每个筘名唯一且区分大小写。

```sh
python dent.py warp.json
python dent.py examples/studio-16.json --reed ten --format csv -o ten-sheet.csv
python dent.py examples/metric-studio.json --format json -o comparison.json
python dent.py examples/skip-8.json
python verify.py
```

建议先核对排名，再用 `--reed` 点选实际上机的筘。表中 `dent` 从可用范围的左端起以 1 编号；`from_left` 从配线区左端起编号。按 `first_end` 到 `last_end` 取经线，`load` 是该齿根数，`ends_done` 是穿完这齿时的累计根数。空齿在终端显示 SKIP，CSV 的首末线号留空。离开织机时记下最后完成的齿号和累计数；回来后从下一行继续。奇数个剩余空位时，右端多留一格。居中与宽度均指计划使用的齿位范围，低密度时这个范围的边缘也可能为空齿。

人读表与 JSON 把密度统一列为 ends/in、上筘宽度为英寸。精确分数有助于比较相近规格，乘 2.54 可把宽度换回厘米。CSV 只含选定筘的逐齿施工单。JSON 还含每把可行筘的排名、排除原因、所选筘、完整施工单。错误码 2 表示输入或输出错误，3 表示没有筘能容纳经线。使用 `-o` 会替换同名输出文件。

## 两项实现难点

1. 容量、幅宽和目标密度会发生冲突。若有 N 根线、筘密度 R、单齿最多 C 根，则使用齿数 d 至少为 ceil(N/C)，最多为可用齿数。实际密度 NR/d 随 d 递减，故只须检查目标齿数 NR/目标密度两侧可行的整数，边界截断后仍覆盖最优解。在所有候选中依次最小化密度绝对误差、完整重复长度 d/gcd(N,d)、使用齿数，最后按筘名字母序确定结果。密度误差非零时仍会给出可穿的方案和精确误差，请自行判断是否接受。
2. 把 N 根线均摊到 d 齿且不重复线号。第 i 齿后的理想累计为 iN/d，取最近整数，边界半根向上取整，相邻累计数之差就是本齿负载。每个前缀偏差至多半根，每齿均为 floor(N/d) 或 ceil(N/d) 根，末齿后恰好 N 根。不同起始相位都可能得到好用的穿法，本工具按固定相位生成可复印施工单。

## 工作流依据与范围

| 直接查阅的参照 | 本项目追赶的能力 | 仍有的差距 |
| --- | --- | --- |
| [Handwoven 读者问答](https://handwovenmagazine.com/sleying-reed-specific-setts/) 有织者具体问 10/12 齿筘如何达到 16 EPI，作者说明均匀分摊并讨论布面条纹。 | 复算两组规格，打印每齿线号和周期，帮助比较可行穿法。 | 文章包含布面效果的经验判断。算法只量化上筘几何和分配。 |
| [NY Handweavers Sley and Sett Charts](https://www.nyhandweavers.org/sley-sett-charts) 指导读者按筘号、目标经密查穿线次序。 | 将同一查询应用到给定总经线数和可用宽度，输出可执行次序。 | 传统图表便于快速浏览大量经密组合；当前一次计算一个目标。 |
| [LoftyFiber Sett Charts](https://learning.loftyfiber.com/weaving-how-to/understanding-sett-sleying-reeds-and-raddles/english-imperial-sett-charts) 解释跳齿符号，并以 12 齿筘、8 EPI 示范。 | 打印可定位空齿和累计根数，复核案例中的空齿比例。 | 跳齿相位取决于现场起始选择，算法给出一种固定选择。 |

上述资料直接显示查找替代筘与确定穿法的需求。对多把真实筘同时排名、按工作位置打印有限齿单，是本作品对需求的延伸。目前缺少织者实机试织反馈。计算假设经线区单一均匀经密、每个可用齿等宽且容许相同根数。筘齿物理厚度、额外边纱、织缩和纱线手感需由使用者考虑。

## 样本来源和运行证据

[采录的原始数值](examples/source-facts.csv) 记录上述 Handwoven 和 LoftyFiber 各自公开的筘号及目标经密。仅重述数字事实；施工顺序由本软件独立计算。两份示范工作单自行设定经线总数为一英寸的用量，筘容量和可用宽度均为示范假设。[公制工作单](examples/metric-studio.json) 是原创合成边界例，包含放不下 119 根经线的小样筘。项目原创示例数据和计算结果按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。运行使用 Python 3 标准库，实测 CPython 3.12.14，依赖遵循 [PSF License](https://docs.python.org/3/license.html)。

- **V0** 用一英寸、16 根线复算两种筘，保留两组完整序列和前缀偏差。运行 `python v0/probe.py` 可重现 [原始输出](evidence/v0.txt)。覆盖一英寸理论案例，尚未纳入有限幅宽和施工单。
- **V1** 加入容量边界、精确公英制换算、多筘排名、按实物齿号居中输出、CSV 与 JSON 保存。运行 `python verify.py` 会重放 [10 齿施工单](evidence/ten.csv)、[跳齿](evidence/skip-8.json) 和 [公制案例](evidence/metric.json)，核对采录数字，与逐一枚举所有可用齿数的参考算法比对 2,448 个小案例。覆盖无解、重复字段、非法选择与输入文件保护。尚待独立审查及实机验证。
