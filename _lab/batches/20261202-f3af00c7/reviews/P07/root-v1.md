# P07 独立导出复核
评审 /root，未参与程序实现。审查提交 c606fd77128d7a0b509d05866a12b9c4cf91aedf。运行 8 个测试和 verify_measured.py，使用独立下载的 NIST 乙醇文件，SHA-256 fc9079a0d2a5d1f7d23aebb7eceb79eb1b8949a05219a1f8fa5d0c55f88898ba，校验 880 对坐标及来源行。手算示例中的 DIF 重复与接点符合 McDonald/Wilks §5.8–5.10。

**OR-01，缺少比例时导出错误物理量。** 删除 examples/difdup.jdx 的 YFACTOR 与 FIRSTY，保留数据。python -B ordinate_relay.py unknown-scale.jdx --out unknown-scale-out 返回成功。输出将第一格记为 −4 ABSORBANCE，正确原件为 −0.1。§6.2.5 定义因子用于物理值换算；兼容性默认不能无声当作已知标定发布。需记录来源，默认拒绝缺失标定或要求明确接受假设，复验 X/Y 两侧和出错后恢复。
  
**OR-02，实际交换能力。** 当前资料维护者只能看到首个失败的简短诊断；可考虑独立重读导出的 CSV 与逐行报告，检查点数、源行、接点、单位、缩放和输入摘要匹配，区分源表已损坏与导出以后的人为改动。用有意改动的成品验证此能力，或依据其他已实测的资料交接差距作深化。
