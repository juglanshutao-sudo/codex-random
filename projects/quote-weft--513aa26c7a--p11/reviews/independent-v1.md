# 引文经纬 · 独立 V1 审查

任务 20261202-513aa26c7a / P11，审查者 creativeqa，非作者。审查提交 `7b4e242cfc9e5536e2556962fcf087a26ab1bb46`。Linux、CPython 3.12.14、Inkscape；从冻结版 git archive 运行。结论为搜索、锁词、双向编号和重开通路通过；六题正式排版须修订。

## 首次看纸样

仅给定英文谜题编者目标，先打开 After the shower 的空白题图与另一题 Pocket atlas 的解图。前者从围裙系带、锈迹、鸭绒和序数四条线索可试出 WAIST / RUST / EIDER / NINTH，首字 WREN，格号引导上下抄写。两张图各自页脚清楚。再核对 brief、README、press.py、quote_weft.py、weft.py。

## 独立排一版

在冻结项目里执行 `python -B /绝对路径/reviews/probe-v1.py /tmp/weft-check.svg`，再执行 `inkscape /tmp/weft-check.svg --export-filename=/tmp/weft-check.png --export-width=750` 打开渲染。使用自写 61 字符引文 “Counterweights, weatherproofing, afterthoughts, overthinking.”、CWWPAO 六槽、六个普通词及原创提示，B 锁 WEIGHTS。唯一解版号 AE5AE2F52D2A。CSV 正向复原 54 个引文字母，再反查每个答案成功。B 改锁 WEATHER，B/C 顺序对换、版号 CD9E6BB84A03；重开原稿同字节。预算 1 单独返回退出码 3。

- **需修复 · 合法题面被页脚贯穿。** 四行引文令第六题的整排答案格覆盖 y=1037–1072，页脚横线固定在 y=1056。渲染图中最后一排被长线从中部划过，填写区受损。题纸和谜底使用同一排版函数。`press.py` 按实际引文行数累加起点，随后每题固定增高 102，却将页脚固定在 1056；验收不能只检查 SVG 存在、编号正确。
- **V2 验收**：重做该六槽稿的空白与解答，两者全部题号、线索、填写格均处于印刷内边距；页脚与题区至少隔一个明确行距。重新渲染并测算边界，保留可手填字号、逐格编号和两个现有小题。紧凑布局或有清楚页序的分页均可。
- **深化方向**：编者解锁后能看见解数，目前只导出首解。可提供有限数量的候选词表并给出差异槽，便于对比两个 W 槽互换，再选定版本印制。用本例去掉 B 锁的两解核对选择、重开和版号。

复现输入、双向检查、页脚坐标在同目录 probe-v1.py 与 probe-v1.txt。已检查真实渲染；未实际打印或组织真人盲解。此为首轮审查。
