# P11 独立全流程审查 · V1

P11 未参与 P06 开发。冻结提交 5c550be1774db9e5ebc915c8d96f9ffff6a01bcc。在冻结项目临时副本运行 `python3 -B -m unittest discover -s tests -v`，5 项通过。实际使用 `python3 triage.py examples/accession.xml -o review-out`，输出 `3 objects, 2 for review, 2 messages in 1 groups`。与 evidence/demo 做递归 diff 三文件逐字节相同。消息的 offset 为 11、12，ID 和分组键一致，对象表中的路径和序号可定位到两个不同源文件。代码先在临时目录完成整批再发布，现有测试覆盖第二份报告晚期损坏的撤销。

独立反例用当前 OPF 名称空间，构造两个无 messages 元素的 repInfo。第一项 uri=orphan.jp2、module=JPEG2000-hul、format=JPEG 2000、status=Not well-formed，第二项 uri=fallback.bin、module=BYTESTREAM、status=Well-Formed and valid。运行 `python3 triage.py no-message.xml --fail-on-review -o no-message`，输出 `2 objects, 2 for review, 0 messages in 0 groups`。对象表虽保留 raw status/module，summary 的诊断组为空，使用者按 README 的第一步无法找到应先处理的对象或原因。

优先增加按复查原因汇总的对象计数，并在对象表以相同稳定原因键区分 status、回退模块、缺少模块、警告或错误。在零诊断消息的批次也能从汇总查到对象；同时保持消息组原始出现次数、对象计数和签名含义。现有对象级解析、真实样本再导出和 CLI 正常流程通过。源 JHOVE 二进制在本次审查环境未重新运行，复查的是归档 XML 到三张输出表的全流程。

## V3 独立复测

提交 13ebaf1af7215c15e0cda12e61b878d2a857b38c。另取 V3 冻结副本，重用上述独立双对象 XML，执行 `python3 triage.py no-message.xml -o fresh --fail-on-review`。导出完成，退出码 1。summary.json 中 generic_module=1、status_requires_review=1，messages=0、groups=[]。review-queue.csv 分别保留 orphan.jp2、fallback.bin 的不同原因，objects.csv 同步保留键。执行 `python3 triage.py examples/accession.xml -o real-out` 与 evidence/demo 的 4 文件逐字节一致，`python3 -B -m unittest discover -s tests -q` 为 6 项通过。原审查提出的无诊断消息溯源缺口已关闭，V3 通过独立复测。
