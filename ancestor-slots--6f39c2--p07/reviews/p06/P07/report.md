# P07 独立评审 · V1

评审人 `/root/p06`，实现负责人 `/root/p07`。2026-12-02 在 Linux / CPython 3.12.14 审读只读快照 `8216893c6a99c13f217831a1b66f97370f8a9873`，路径 `/workspace/review-6f39c2/8216893c6a/ancestor-slots--6f39c2--p07`。本项目为终端文本/JSON 工具。脚本、解析器和普通夹具的 SHA-256 分别是 `fd8541b2d9463e671d876582568545a98bff338a6337f3b165c420506c6113fb`、`950f28111e8579fc6244da8fed0409a7a3dc27c5af0f8089da62e3fb35bfd1aa`、`4ebe9294f44bc77607a82f049d7c73fdee113e183a39f1d5a93da5b853805816`。

- 在快照独立运行 `python3 -B -m unittest discover -v`，10 项通过。公开 CLI 运行 river 根 R 深度 4，各代已知/唯一为 2/2、4/3、1/1、0/0；两条 C 证据路径长度各 2，两条 E 的分别 2 和 3。检查文本循环命令，程序给出闭合链 A→F1→B→F2→A，列号 L6/L13、L10/L16，未给出误导性的数字。
- 独立审查 GEDCOM 7 规范第 3 章 FAMILY_RECORD 与 ADOP-FAMC、Gramps 论坛关于定位重复祖先的实际请求，核对 reader 的直接/嵌套指针、过滤、路径乘数与证据生成。闭环识别与来源定位满足中央验收。资料见 [GEDCOM 规范](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html) 和 [Gramps 讨论](https://gramps.discourse.group/t/pedigree-collapse/782)。
- 高优先，默认关系范围可能受悬空收养家庭指针影响。造一名孩子，直接 FAMC @F@ 无 PEDI，ADOP/FAMC 指向 @F@ 下的 WIFE。默认得到 0 个位置。仅将事件家庭改为不存在的 @FX@，V1 以状态 0 正常生成两位父母、没有任何注记。应在读取后核对 ADOP/FAMC 的实际目标类型/存在性，指出源行并拒绝无法核实的非 VOID 引用。不得因正常的单独事件而虚构直接父子链接。问题输入 SHA-256 为 `5ed468c7a389ef1e86eefb8982e96038f649898500178fb04dbda134813e8177`。
- 中优先，家庭成员的反向记录缺失未被提示。删掉一个被 FAM.HUSB 指向人物对应的 FAMS，保留另一个角色与孩子双向指针。程序计入两人且 notes 为空。按规范 FAMILY_RECORD，角色对应的 INDI 须用 FAMS 回指。建议保留宽容计数，给使用这一家庭角色的路径标注核对位置。输入 SHA-256 为 `20d3e653d907561737a17a4a8ace4cddb697b7dd8627b741bb120d89e39c86d2`。
- 复现命令，在快照目录运行 `python3 -B /tmp/review-p06/P07/challenge.py ancestor_slots.py`。挑战脚本、输出及循环/树样本的运行输出在 `/tmp/review-p06/P07/`。两处已送达负责人。本轮不支持无条件通过，等待新固定版本复验。验证聚焦于 GEDCOM 7 的录入关系、路径见证与计数；未对真实家谱身份或遗传关系做推断。
