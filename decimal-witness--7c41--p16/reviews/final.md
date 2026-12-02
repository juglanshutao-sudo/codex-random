# Decimal Witness 独立终审

2026-12-02 UTC，审查人 /root/finish_b。临时目录独立解开 `97e4d0b`，旧版 CLI 取自初审基线 `0db149d`。运行环境为 Linux、CPython 3.12.14，审查人未参与这两个版本的实现。

**V2，旧反例重放。** 由旧 CLI 用一行 `r = load 1` 生成有效收据，再将 initial 字段单独替换为 JSON null。旧版 replay、compare 左侧 null、compare 右侧 null 均错误返回 0；run 显式传入 null 返回 2。使用相同程序、文件与参数，新版四条路径均返回 2 并指出上下文必须为对象。原有正常与陷阱收据分别成功复演 7、5 条指令。

**V3，新算例与收据。** 以精度 4 运行下列脚本。行号含首行注释。

```
# fee calculation
context prec=4 rounding=half_even
fee = load -0.000
c = quantize 2.1000 0.01
r = div 10 6
clear Inexact
flags
s = div 20 6
trap +Rounded
fee = quantize 9.9995 0.01
unseen = load 24
```

c、r、s 分别为 2.10、1.667、3.333。第 10 行再次触发 Inexact 和 Rounded，以 Rounded 陷阱停止；fee 仍为第 3 行装入的 -0.000，unseen 未写入。run 退出 1，跨进程 replay 返回 0，验证 9 条已执行指令。Rounded 事件在第 4 行首次置位，在第 5、8、10 行再次触发。Inexact 则在第 5 行首次置位，第 6 行清除，第 8 行再置位，第 10 行再次触发。第 7 行 flags 不产生状态变化事件。

两次分别改动这份新收据。把上次 fee 值的 sign 从数字 1 改为布尔 true，诊断定位 `/report/steps/8/previous/value/sign`，输出 expected 1, got true；在操作数值内新增名称为 `memo/~` 的字段，定位 `/report/steps/8/operands/0/value/memo~1~0`。两次都准确指出源文件第 10 行，replay 和 signal 的退出码均为 2，后者未输出受损收据的旗标史。

项目自带 14 项测试通过。重跑 `python3 -B rounding_check.py`，八种舍入模式各 232 项，共 1,856 次量化及旗标转移与整数算法一致。

**结论：通过。** 显式 null 反例已闭环，程序能区别精确去尾零与非精确运算的旗标，能定位复演的首个差异字段并从有效收据回溯信号历史。
