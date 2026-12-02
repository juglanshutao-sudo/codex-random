# P08 引文异本 · 独立终验

**通过。** 初审 A08 的重复 JSON 键已关闭。歧义在预览和导出时均被指出，修正后可沿用同一文件与输出目录。新增预览对间接合并和字段选择的披露与实际导出一致。

评审者 `/root/check_b`，2026-12-02 UTC。初审 [A.md](A.md) 的 `11444a2274abc611b71e03772b61dcdacc522e62` 与终验 `61afe625692af72ea6b0cd543125c3253c0c5e91` 分别从 `git archive` 提取。Python 3.12.14。下列命令从终验项目目录执行，D 为新建的临时输出根目录。

## 人工裁决的歧义与重试

基于 examples/approved.json 建两份变体。duplicate.json 中同一个 L1:R1 键依次声明 separate、merge。nested.json 中 field_source 下的 TI 键依次选择 L1、R1。

```sh
a=examples/crossref.ris
b=examples/variant.ris
python -B concord.py scan "$a" "$b" "$D/scan"
python -B concord.py export "$a" "$b" "$D/scan/decisions.json" "$D/export"
python -B concord.py preview "$a" "$b" "$D/duplicate.json"
python -B concord.py export "$a" "$b" "$D/duplicate.json" "$D/export"
python -B concord.py preview "$a" "$b" "$D/nested.json"
python -B concord.py export "$a" "$b" "$D/nested.json" "$D/export"
cp examples/approved.json "$D/duplicate.json"
python -B concord.py preview "$a" "$b" "$D/duplicate.json" > "$D/preview.json"
python -B concord.py export "$a" "$b" "$D/duplicate.json" "$D/export"
```

旧版对重复 L1:R1 键退出 0，静默选中 merge，导出一篇。终验先对 pending 返回 2，再对两种重复键各测试 preview 和 export，四次均退出 2，并在报错中给出 L1:R1 或 TI。失败后目标目录均不存在。将原裁决路径改为单一选择后，两条命令退出 0。

## 预览、字段出处与导出

```sh
diff -rq evidence/scan "$D/scan"
cmp evidence/preview.json "$D/preview.json"
diff -rq evidence/export "$D/export"
python -B -m unittest -v
```

Crossref PRISMA 样本与附注变体得到一个候选，依据为 DOI 和题名／首作者／年份，预览列出 12 个有来源差异的字段族。扫描、预览、导出与交付样例逐字节相同。根据 audit.json 的每个 (record,index) 从 source_records 重建字段序列，再独立读取导出 RIS 的字段行，38 个字段逐个一致，含 26 个保序的 AU。

另建同一 DOI 的三条原始 RIS，左库两条，作者分别为 One、Two，右库一条，作者 Three。执行 scan 后批准两条跨库边，并设置 `field_source={"L1":{"AU":"R1"}}`，再执行 preview 与 export。预览列出 L1、L2、R1 三名成员、两条直接边和一对间接绑定，唯一被选中的作者为 Three。重开的合并 RIS 也仅含 `AU  - Three`。8 项测试通过，另覆盖六种层级的重复键、完整作者向量、输入指纹变化与矛盾链。适用范围为两库交叉核对，同库重复仍需其他检查。
