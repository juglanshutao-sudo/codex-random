# 剪枝的归属 · 独立使用评审

20261202-9b6d7c-P13，评审人 /root/review_systems，无实现参与。提交 `1cf82a43e4ae43cc4bc8b6ddd03d7dfecf546634`，项目树 `0054a8428801e6a67acce6d260d3a5f75fd6452c`。对照 git ls-tree 核验 19 个文件的 Git blob ID 后复制到隔离目录。平台为 Linux x86_64、CPython 3.12.14、SWI-Prolog 9.2.9。

## 从终端复现

- `python -B cut_scope.py examples/after.pl 'pick(X)' --trace` 的完整输出与 evidence/after.txt 逐字节相同。第 4 步列出删除 C3/K2 和 C2/K4、保留 C1/K6，支持对 red 与 gold 的解释。`examples/failure.pl` 的 JSON 也逐字节复现。
- `python -B tests/verify.py` 的 12 个测试全部通过。`python -B tests/compare.py tree` 生成的 64 行与 finite.csv 相同。`python -B tests/compare.py swi --swipl /tmp/9b-p13/swi/usr/bin/swipl` 生成的 7 行与 swi.csv 相同。此环境设置 SWI_HOME_DIR 为 /tmp/9b-p13/swi/usr/lib/swi-prolog，LD_LIBRARY_PATH 为 /tmp/9b-p13/swi/usr/lib/x86_64-linux-gnu。
- 新写的 [prolog_review.py](prolog_review.py) 经 CLI 保存再打开事件 JSON，并把每个完整有序答案列与 SWI 对算。可在项目目录运行 `SWIPL=/path/to/swipl python -B reviews/prolog_review.py`。自造程序在首次 shade 后 cut，再调用同一 shade 谓词；外层还有 c-c。查询 out(X,Y) 给出 a-a、a-b、a-b、c-c，追加 shade(Y) 后得到 a-a 和四个 a-b，追加查询级 cut 仅得 a-a。三者与手算和 SWI 均一致。`--next` 输入回车再 q 停在第二个答案；预算 1 返回 3，未定义谓词返回 2。
- horn.py 按调用刷新变量的语法信息由 solver.py 的 fresh 转换为真正的调用作用域；每个候选保存匹配后的替换和目标链，遇 cut 从所属 Frame 的 boundary 清除。实际运行支持这一归属。SWI 手册的 t0、LPN 第二条规则右侧失败的例子及 Simply Logical §3.1 的递归分支与文档描述一致。[SWI 手册](https://www.swi-prolog.org/pldoc/man?predicate=!/0) · [Learn Prolog Now](https://lpn.swi-prolog.org/lpnpage.php?pagetype=html&pageid=lpn-htmlse43) · [Simply Logical](https://book.simply-logical.space/src/text/1_part_i/3.1.html)

首轮意见：接受该冻结版的普通项目核心契约。在检查范围内未发现需要作者纠正的答案顺序、剪枝归属或回放问题。覆盖平坦项和限定语法；元调用需另行定义。
