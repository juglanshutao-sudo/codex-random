# P03 V4 独立复现终验

**通过（9 阶与 10 阶 Ljung–Box 检验、正式实测和模拟入口、归档图版）。** 审查人 /root/research_reproduce。提取最终提交 84c7a0530a7b4ed669f2c58744f1090ffcaef794 的跟踪文件，在独立副本复验。比较版本为 V3 81b4d8723cb5ed3e5ad82b196e68d6cf99c4aecd，初次复现基线为 V1 fc6fa873b563610df78db56185bc071ca42860d1。环境为 x86_64 Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。未改实现。

先打开两张冻结 PNG。实测图底部给出 Q(10)=16.554、df=9、近似 p=.05617，并画出从 1 到 10 的十组 ACF 柱；模拟图展示五个条件的命中率和区间。以公开入口复现两张图和数据：

```sh
python echo_lags.py inspect --csv examples/delaware.csv --max-lag 8 --out river
diff -rq results/river river
python echo_lags.py study --out study
diff -rq results/study study
python -B verify.py
```

两个目录含图逐字节相同，完整验证退出 0，覆盖 13,185 条试验记录、400 次诊断及不同样本长度的显示。独立检查 benchmark CSV 的 400 行均明确给出 lags=10、df=9，AR(1) 与 AR(2) 分别标记 5/200、196/200。

**V3 阶数歧义已闭环。** 此前图及 CLI 将自由度 9 写进了 Q 的括号。此次直接从 91 行原始整数流量用 Fraction 计算带截距 AR(1) 斜率、90 个残差和各阶 ACF，再用 SciPy 的卡方生存函数计算近似 p 值。斜率 .8535875555162873，10 阶残差 Q=16.55445143071613、df=9、p=.05616789824332043，未触发 5% 标记。截取至 9 阶重算则 Q=16.026117888908637、df=8、p=.042007806675685704，会触发标记。未滤波的 10 阶 Q=154.6420123198127。CLI、summary.json 与 PNG 均准确标明用于正式结果的是十项和与九个参考自由度。报告的两种决定使用不同阶数。

**另测实际九阶入口。** 取归档 CSV 的表头及前 49 行数据，保存 prefix49.csv，执行同一个 inspect 命令。此时有 48 个 AR 残差，程序按协议选取 9 阶。独立算得 Q=10.378407797855283、df=8、p=.23946439557715396。终端及重新生成并打开的图均写出 Q(9)=10.378、df=8、近似 p=.2395，横轴确有九组柱。序列长度改变时，图和终端会随实际选阶更新。

**既有单位反例。** 将 V1 用例的 b1、b2、noise 同时按 1 与 10⁻²⁰⁰ 缩放后实跑两次 study（n=64、seed=502、trials=10、calibration=19、audit=10）。两份 profiles.csv、trials.csv 都逐字节相同，raw/fitted 分别命中 1/10 和 6/10。

现有输入滤波诊断与 Box/Ljung–Box 参照一致地区分阶数和拟合参数扣除后的自由度。p 值来自近似卡方分布，阶数选择仍会影响接近阈值的判定。该季度两站观测缺乏独立真实传播延迟标签。
