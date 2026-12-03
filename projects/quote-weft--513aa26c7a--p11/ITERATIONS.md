# 实作记录

## V0 · 四种组合

目标是手算一份库存，判断相同的 A 是否各用一次。运行 `python evidence/v0/probe.py` 实际枚举四组，只有 ATE + A 与 “A tea?” 的四字母完全相同，其余逐一列出多余、短缺字母。[原始轨迹](evidence/v0/raw.json) 与 [冻结摘要](evidence/v0/SHA256SUMS) 可复核。这时尚无题锁、格号和纸样。

## V1 · 可重开的两份纸样

增加编辑稿、记忆化有限搜索、题锁、计数及预算状态、版本约束和 SVG/CSV 输出。正常样例的制作命令为 `python -B quote_weft.py make examples/shower.json editions/shower` 与相应的 ember 命令，仓库已收录输出，再运行请换新目录。shower 在 9 个状态得到唯一解，ember 在 5 个状态得到唯一解，松开 A 后有 3 解。两道题分别用到 19、18 个格号。

执行 `python -B verify.py`，与 100 组笛卡尔穷举结果一致，两份从成品重开导出与原文件逐字节一致。锁定含 X 的词、搜索预算为 1、已存在输出目录、改错首字母、修改已有版的提示均走到预期错误路径。[原始输出](evidence/v1-verification.json)

排版比较了横排长卷、双栏词条、分开两页、单页上下结构。选上下结构，可在一个视野里反复对号，保持单列提示的阅读顺序。用 `inkscape editions/shower/worksheet.svg --export-filename=evidence/shower-worksheet.png --export-width=794` 渲染题纸，以同样方式渲染 ember 的答案。实际打开两图查看，格号、提示及句末句点可读，空白题纸未填字母，答案图有完整回填与署名。[谜底图](evidence/ember-answer.png)

V1 范围为英文 ASCII 的单页小题，未作实体打印及独立试解。此处冻结供独立复核。文件摘要见 [冻结清单](evidence/V1-SHA256SUMS)。

## V2 · 六槽单页边界

按独立评审的 61 字符稿重现末题被页脚划过。输入、锁与 54 个格号保持同一版 AE5AE2F52D2A。排版先算引文占高和每题提示行数，再按页面剩余高度分配提示与填写格间距。原来最后一排在 1037–1072，页脚为 1056；修订后在 910–945，留出 111 个画布单位（约 29.4 毫米）。答案格继续使用 35 单位高度。额外用五行引文、六条双行提示、36 字符标题压力测试。执行 `python -B verify_layout.py` 检查两种纸张并重开四个输出；`python -B verify.py` 仍与 V1 原始结果逐字节相同。

Inkscape 以 794 像素宽实际渲染并查看了[修订前](evidence/v2/before.png)、[空白题](evidence/v2/worksheet.png)及[谜底](evidence/v2/answer.png)。[前测](evidence/v2/before.txt)、[后测](evidence/v2/after.txt)、[逐行界限](evidence/v2/geometry.json)提供可复查数值。未进行实物打印。

## V3 · 题表对照与选版

独立评审需要在 B、C 两个 W 槽互换时比较提示，再决定印哪套。此前松锁只显示解数及第一组答案。新增 `solve --show N`（1–12 套），显示每套相对第一套的差异槽和替代提示。先缓存每个子树的解数，读取某个名次时直接跳过整棵子树。无须把全体题表留在内存。`make --choose TOKEN` 比对稿件、锁与所选答案的完整摘要再印制。

实际运行 README 的 Workshop margins 两版命令。解锁后共 2 套，编号 1、2 各自重开并反查 54 个格号。第二套 B=WEIGHTS、C=WEATHER，版号 2c3b1ed89d19，与首套 9e78c61d833b 不同。分别查看实际重开渲染的[题纸](evidence/v3/reopened-worksheet.png)与[谜底](evidence/v3/reopened-answer.png)，B/C 提示与所选答案匹配，页脚显示选择的版号。改动 WEIGHTS 的提示后沿用旧选择退出 2，预算 1 退出 3，两者均未留下目录。

`python -B verify_selection.py` 另以六个同字母异序词创建 720 份已知排列。前 12 套与独立排列结果逐项一致；从 1 到完整搜索 64 个状态之间的每个预算均返回合法前缀。[原始输出](evidence/v3/verification.json)保存两份选择串、两版回读和预算序列。继续执行 V1 核心、V2 几何及六槽重开回归。仍以有限词库为范围，每次列出至多 12 套；尚无实体打印数据。
