# P08 侧车溯源簿 · V1 独立审查

批次 20261202-513aa26c7a，审查任务 /root/practical，被审提交 `3f215186c8ae5312d52afbd70145a943fbd147af`。从该提交单独导出项目，在 Linux x86_64、Python 3.12.14 下运行。核对 briefs/P08.json、README、inheritance.py 的 entities/levels/chains、impact.py 的 inventory/key_result/preview/export 与报告。采用规范与手算预期作为独立基准，本环境没有安装 PyBIDS。

## 通过范围

原创数据中有两名参与者、带会话的两个 task、三份 raw 扫描和一个应排除的 derivative。改根层 memory 侧车，同时修改 TR、将 false 改成数字 0、删除嵌套对象的一项并保留显式 null。两名参与者各有一份有效值变化；第二名的 TR 和整个嵌套对象均受本地保护，另一 task 的扫描列为 out_of_scope。为局部侧车增加与上层相同的 null 后，逐键汇总得到 1 个 source_only 与 2 个 out_of_scope。人为制造同层竞争时返回 1、留下候选组；重复 JSON 键返回 2 并未生成输出目录。另进程结束后重开两份文件，逐扫描核对 CSV/JSON 分类，逐键比对两版来源链，且目标文件摘要与原始字节吻合。规范例 1 重演得到 TR 1→2、3→3，两者 TE 均为 0.04。作者的 8 项测试通过。[BIDS 1.11.2 继承规则及示例](https://bids-specification.readthedocs.io/en/v1.11.2/common-principles.html#the-inheritance-principle)

## 深化方向：零匹配时帮助管理员定位索引拼写

两份 memory 图像名含 run-01，目标改为根层 task-memory_run-1_bold.json。命令成功退出，三份 raw 均列 out_of_scope。当前 README 已声明逐字匹配，覆盖了本轮核心范围；但修改前预演会让管理员难以区分该侧车确实无关，还是混用了同一数值索引的补零形式。BIDS 把 index 定义为可补零的非负整数，sub/task 等 label 则有独立身份。建议在零匹配时列出具体候选及差异实体，以真实 PyBIDS 或 Validator 对照说明规则，再决定是否合并数值拼写。验收应同时覆盖 run-1/run-01、不同 task、两个有不同拼写的 sub 标签和同层歧义，确保诊断不会擅自合并参与者。未在真实影像或临床采集中验证，所有判断只使用路径和 JSON。[BIDS 实体定义](https://bids-specification.readthedocs.io/en/v1.11.2/common-principles.html#entities)

## 复跑与证据

```sh
python3 -B evidence/v0/check.py
python3 -B verify.py
python3 -B reviews/probe-practical.py
```

[独立输入及 CSV/JSON 核对](probe-practical.py) · [五种边界的实测结果](probe-practical.txt) · [例 1 及原有测试重跑](replay-practical.txt)
