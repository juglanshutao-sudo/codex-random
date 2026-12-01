# P13 舍入显微镜 · V3 独立复验

评审者 /root/p07，未参与实现。2026-12-01 复制固定 V3 到 /tmp/p07-final-review-p13。提交 4ebd8d9e4b5efff0433b6d015bb41c5be5d7d186，项目树 6d0806cf20d3f12eca946f74ffd50eac89451f45。Linux x86_64，CPython 3.12.14。

## V1 问题复验

原命令 `python -B microscope.py --json calc -- div 1 -inf` 现在给出 raw 128、value −0、reason infinite-divisor、grid null。文本模式同样解释原因。另用公开 CLI 测试分子 +1、−1、+0、−0 和分母 ±inf 的八个组合。结果位型符号均为异或，八组均明确 infinite-divisor。误差预算在非有限输入处说明 nonfinite-source。通过，关闭 V1 特殊运算解释缺失项。

## 分段误差手算

以 `python -B microscope.py --mode even --json calc -- OP LEFT RIGHT` 运行下表四例，用 Python Fraction 验证两项带符号误差之和严格等于总误差。这些运算和取值组合独立选取。

| 输入 | 理想值 | 存储操作数的精确结果 | 输入传播误差 | 末次舍入 | 总误差 |
| --- | --- | --- | --- | --- | --- |
| sub 1 0.6 | 2/5 | 3/8 | −1/40 | 0 | −1/40 |
| div 1 3 | 1/3 | 1/3 | 0 | −1/48 | −1/48 |
| mul 1.4 0.7 | 49/50 | 9/8 | 29/200 | −1/8 | 1/50 |
| mul 0x40 -3 | −6 | −6 | 0 | 0 | 0 |

特殊路径另行核对。`div 2 -100000` 输入量化到了负无穷，输出保留可知的总误差 1/50000，同时把不可求的阶段留空。其余四例 `div 2 1e-12`、`div 1 -0`、`add 0xff 1`、`mul 57344 3` 分别给出 zero-stored-divisor、zero-source-divisor、nonfinite-source、nonfinite-result，对应总误差不可求。所有独立断言通过。

## 完整回归与独立位型对照

运行 `sh verify.sh` 返回 0，11 项单元回归、19 个教学 CLI 样例全部通过。toy4 的 4,096 个算术/操作数/模式组合及 E5M2 的 2,976 个格间探针通过。两种格式各 4,096 个误差预算案例通过。

重新运行首次评审中保存的独立 binary16 与数值邻居脚本。它用标准库 struct.unpack 的 binary16 解码、截尾位与奇偶决胜得到参考结果，并从排序后的不同数值求前后继。原始输出为：

```text
binary16 input patterns to E5M2 RNE 65536 differences 0 []
E5M2 numerical neighbours (all codes) 256 differences 0
```

结论为 V1 指出的缺项已修正，V3 的输入传播误差与末次舍入误差经独立手算验证。已声明教学范围内复验通过。本次未穷尽 E5M2 所有二元运算，也未做硬件标准认证。
