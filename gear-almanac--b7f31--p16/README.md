# 齿轮历 Gear Almanac

想找两个日历周期同时回到指定位置的日子，可以把每个周期记录为一个名称、长度和已知命中日。齿轮历合成这些规则，给出重复间隔、任何闭区间的准确次数和可翻页的日序。两条记载互相矛盾时，报告会指出原始规则、最大公约数和整除余数。

**试一次历轮重现。** 使用 Python 3.10 或更新版本，切换到本目录。应用只需标准库。

```sh
python3 -B almanac.py examples/calendar-round.json --from 1900-01-01 --to 2120-01-01
```

260 日与 365 日的周期每 18,980 日重合。以 2012-12-21 为已知锚点，此窗口的五个公历日依次为 1909-01-16、1961-01-03、2012-12-21、2064-12-08 和 2116-11-26。两次之间跨越的公历年数会受闰日影响。这个例子重现一组已知历轮组合，全部日期都从相同锚点投影。锚点及其历名见史密森学会教材第 8、9 页。[The Maya Calendar System](https://maya.nmai.si.edu/sites/default/files/resources/The%20Maya%20Calendar%20System.pdf)

## 按历名查日期

已知 Tzolk’in 数字和日名、Haab 月内日和月名时，可直接查询。下面输入的是公开算例给出的阿波罗 11 号登月当天的历名。1960–1979 年只有 1969-07-20 一次命中。[公开历算实例](https://www.russellcottrell.com/longCount/) · [NASA 任务纪要](https://www.nasa.gov/wp-content/uploads/static/history/SP-4029/Apollo_11a_Summary.htm)

```sh
python3 -B almanac.py --round "4 Ajaw" "18 Sek" --from 1960-01-01 --to 1979-12-31
python3 -B almanac.py --round "4 Ajaw" "4 Kankin" --from -1 --to 1 --json
```

第二组历名本身无法相遇，输出指出两个周期的最大公约数为 5、相位差为 1。历轮模式固定以 2012-12-21 为第 0 日，接受 20 个尤卡坦日名和 19 个月名。运行 `--help` 可列出全部名称。大小写及直撇号、弯撇号和省略撇号视为相同拼写。Tzolk’in 数字取 1–13，Haab 常规月份日期取 0–19，Wayeb 取 0–4。公历相关性使用教材所列锚点，其他相关常数、长纪历和地域名称变体超出当前范围。[原始终端输出](evidence/named-apollo.txt) · [不可达名称对](evidence/named-conflict.json)

## 编写与查询

规则文件为 UTF-8 JSON。下面两只轮盘每隔 6 日和 9 日经过一次标记。第一只在公历 2023-12-30 已经过标记，第二只在相对第 1 日经过。

```json
{
  "epoch": "2024-01-01",
  "rules": [
    {"name": "六日盘", "every": 6, "at": "2023-12-30"},
    {"name": "九日盘", "every": 9, "at": 1}
  ]
}
```

`epoch` 指定相对第 0 日，可省略。省略时全用整数日。恰好满足 `(t-at) mod every = 0` 的整数日命中这一条规则，锚点前后均有效。每条规则一个相位，所有规则取交。空规则数组表示每一天。周期必须为正，名称唯一；周期和相对日均接受十进制整数字符串。公历使用延伸格里高利历的 0001–9999 年，无时区；此范围外的相对日继续精确计算，JSON 的 `date` 为 null。

```sh
python3 -B almanac.py examples/workshop.json --from -50 --to 50 --limit 2 --offset 2 --json
python3 -B almanac.py examples/conflict.json --from -40 --to 40
python3 -B almanac.py examples/workshop.json --from=-10000000000000000000000000000000000000000 --to=10000000000000000000000000000000000000000 --limit 0 --json
```

窗口包含两端。`--offset` 跳过命中次数，从 0 起；`--limit` 默认 10，取值 0–1000。设为 0 只取统计。程序由序号直接定位，深翻页无需读取前面的命中。输入文件参数写为 `-` 可从标准输入读取。输出可重定向保存；`--json` 中所有整数为十进制字符串，下游 JavaScript 可用 BigInt 无损读取。

| 结果 | 如何理解 |
| --- | --- |
| aligned，count 大于 0 | phase 是完整解集的标准余数，period 是最短正重复间隔，first 和 last 是窗口两端最近命中 |
| aligned，count 为 0 | 此窗口没有命中，规则本身仍可重合 |
| conflict | 任意窗口都无命中。witness 给出两条原始规则的名称、原始锚点、周期与余数 |
| 退出码 2 | 输入无效，例如终点在起点之前、日期不存在、名称重复。诊断写入标准错误 |

合法查询（包括冲突）退出码为 0。文本结果参见 [历轮示例](evidence/calendar-round.txt)，闰日冲突可查看 [保留源日期的见证](evidence/leap-conflict.txt)，机器结果参见 [翻页例](evidence/workshop.json)、[冲突凭证](evidence/conflict-v2.json) 与 [大整数空预览](evidence/big-window.json)。

## 为什么能快速合成

已有解为 `t = a + M·k`。加入余数 b、周期 n 后，令 `g = gcd(M,n)`。若 g 整除 b−a，在模 n/g 下求 M/g 的乘法逆元得到最小非负跳数 k；新周期为 M·(n/g)。n/g 等于 1 时跳数为零。归纳得到标准余数和所有解，重复规则及互相整除的周期仍保持最小周期。

合并失败时，先前的一条原始规则一定与新规则冲突。若新规则与每条旧规则均相容，则它们分别在相应的最大公约数上与旧解同余；这些公约数的最小公倍数为 gcd(M,n)，可从各素数幂的最大指数看出。这与合并失败矛盾。引擎只在失败时回查旧规则，返回第一对具名证据。设规则数 r，成功时执行 r 轮算术操作，首次失败至多再做 r 次公约数运算。大整数运算成本随位数增加。

解集首项为 `lo + (a-lo) mod M`。若首项在闭区间内，计数为 `1 + (hi-first)//M`，首末日和翻页均无需遍历窗口。运行时空间主要由输入规则和该页返回条数决定。

## 对照、复验与状态

合成的是精确整数日周期；可变月份长度、随机事件、非整数天文周期和时分秒无法由单个恒定整数周期表达。具名历轮模式从史密森学会公开锚点推算，通用 JSON 模式由文件自行设定原点。立项与参照、带日期的使用依据及开发阶段记录见 [研发记录](EVIDENCE.md)。

```sh
python3 -B probe.py
python3 -B -m unittest -v
python3 -B round_check.py
sha256sum -c evidence/v3.sha256
```

另有可选对拍，用 SymPy 1.14.0 环境执行 `python3 -B reference_check.py`。应用、样本和必做测试均可离线运行。项目样本、实现与测试为本项目编写；数学例题和历轮事实列有来源，未打包任何第三方代码、文字或图片。

## 本批独立验收

已验证源码版本 [`76aafc13fa`](https://github.com/juglanshutao-sudo/codex-random/tree/76aafc13faf78993bfc8df1a833b72ad694204a4/gear-almanac--b7f31--p16)。独立审查记录见 [P16-p05](../_lab/batches/20261201-b7f31/reviews/P16-p05.md)。
