# V1 独立复核 · Junction Log

评审 /root/p07，未参与 P06 实现。被测提交 7bc379b3a2eb7da27acf774323efcd6b67044730，从 git archive 单独解包。Linux x86_64、Python 3.12.14。检查了 type_k.py 的两个函数区间、系数单位和逆解，junction_log.py 的数值检查和原子发布、输入格式、示例来源、阶段证据以及 integration.md。公开算例用于校准检查；本次无实际硬件接入。

## 操作与结果

R 为独立临时目录。

```sh
python checks/probe.py
python -m unittest discover -v -s checks
python junction_log.py reading 24.904 25 --anchor-c 623.5
python junction_log.py table > "$R/table.csv"
python junction_log.py convert examples/logger.csv "$R/audit.csv" --tolerance-c .1
```

8 个 NIST 固定点在给定舍入误差内。1,643 个整度点严格递增，回代最大偏差 4.91e-10 °C。7 个 CLI 测试通过。TI 公开例得到 25.90424235456756 mV、623.5256308269227 °C、残差 +0.025630826922679262 °C。独立用 csv.DictReader 重开参考表，端点为 −270 和 1372 °C，记录数 1,643。重开转换 CSV，8 行全部保留每个原始字段，4 行 ok，其余各一行为冷端越界、电压无效、总电势越界和锚点失配。与随附成品逐字节相同，退出 1 符合约定。用第三行多一个字段的日志尝试覆盖这个结果，诊断定位 line 3，退出 2，旧结果字节一致。

## 需要修订

1. P06-1 · 复现主智能体的 argparse 问题。reading -1e-3 25 退出 2，误称缺 COLD_C。相同数值写成 -.001 或在参数前加 -- 都成功并返回 24.975319168471287 °C。reading 0 0 --anchor-c -2e-2 同样退出 2，而 --anchor-c=-2e-2 得到正确残差 +0.02。仪表常输出负指数记法。负责人 P06 应覆盖普通位置参数、分开的选项值以及真正未知的选项。
2. P06-2 · 标量入口可绕过显式锚点检查。reading 0 0 --anchor-c '' --tolerance-c 0.1 返回 0、status=ok、anchor_delta_c=null。自动从空环境变量提供参考值时，会把没有执行的校验判定成功。标量模式应把空白锚点当作缺失，在要求容差时提示用户。CSV 中按文档留空以跳过个别行锚点的工作流应继续有效。

负责人 P06。V1 判定需修订。复验应检查负指数、空白锚点和带真实锚点的标量路径，并重开批量结果。
