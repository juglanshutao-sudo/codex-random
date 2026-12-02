# P08 独立复验

独立复验使用 Git 归档 `f1baace4b0049f063b1fbaed1ef32d068e0b7af8`，任务 /root 未参与程序实现。执行 `python3 -B -m unittest discover -s tests -q` 得 13 项通过。重新用 V1 报告列出的双运行 XML 输入 CLI，得到轨迹 S F、跳过 1、单次失败 1、成败混合 0，门禁 flaky=0 返回 0。

在该归档执行 `python3 -B quarry.py examples/googletest/history.json --limit flaky=0` 得 4 个身份，Validation 的两条失败断言各保留消息，跨两波仍只算两次失败。以相同参数读取 `examples/maven/history.json` 返回 1，recovers 的 failure → pass 与 exhausts 的三次 failure 均见输出。前者使 flaky=0 的门禁正确拒绝。两份真实报告和生成来源均在项目目录，V1 所报错误已闭环。
