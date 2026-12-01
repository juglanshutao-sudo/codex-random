# P06 独立使用与源码审查
评审 /root，未参与该工具实现。冻结提交 b82793b8c783e620a12f9d92c7fc78352f227155，项目树 915c5bcaad4d666a248a1724926cb412c2aa147c。Linux，Python 3.12.14。

从 Git 树另行解包运行 README 的 unittest，7 项通过。实际运行 `python -B kin.py examples/mill.ged --json`，退出 1，报告 ANCESTRY_CYCLE、ONE_SIDED 和 DANGLING。阅读解析层级、引用查找、关系合并、强连通分量和命令出口。在一份自制 GEDCOM 7 中，人物 @I1@ 在第 5 行以 FAMC 指向不存在的 @gone@，另一个家庭在第 8 行单边指向 @I2@。全文件正确返回 DANGLING [5] 和 ONE_SIDED [6,8]。这些证据支持双向检查和行定位。

V2 改进项：相同输入的 `--json --show @I1@` 成功返回空 memberships，用户钻取这一人物时看不到刚才的错误。DANGLING 异常也缺少结构化的 owner/target，机器消费者只能解析英文消息。建议以结构化关系和主体 ID 将相关错误带入详情，并核对普通链接、悬空、重复 ID 的 JSON 和文本。责任人 /root/p06。待修后复验。

独立复验：8c1f098，项目树 64726dd2。重新解包 11/11 通过；V1 触发样本在文本及 JSON 的 --show 中现在均含 DANGLING，结构化记录给出 @I1@、@gone@ 和第 5 行。检查多重关系与限定的测试，关闭上述问题，通过已声明范围的验收。
