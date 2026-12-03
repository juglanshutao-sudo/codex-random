# P07 · 碑铭逐行校样核对 · V1

独立评审者 /root/review_practice；运行于 2026-12-02 UTC。冻结提交 fcc3cf422d56fd98f0cb72ce7657de17eefafacc，树 5dc13aae8ca230261bc4e92c520190141da25942。Linux 6.18.64 x86_64，Python 3.12.14。按 git ls-tree 的 blob SHA-1 逐项匹配工作树后，复制冻结文件到 /tmp/practice-9b-drV3fi，各命令在隔离目录运行。输出由另一次文件打开读取。

## 公开读法与独立输入

执行 `python -B lapidary.py examples/irt27-excerpt.xml --out irt`，再开 proof.txt 和三个 TSV。行 4 的刻面为 `◇p VI cos IIII`，编辑栏为 `[im]p(eratori) VI co(n)s(uli) IIII`；marks.tsv 中 im、eratori、n、uli 均在源文件第 11 行，可凭不同树地址定位。proof.txt 的 SHA-256 为 `9ef887357f51d7713ecb6bf928627b6c40bdd95924e82912ddbac21bef732a4e`。这是已出版材料的节选重编码。另据 EpiDoc 指南的 IRT 28 例，独立录入缩写与数词间相邻补字。[EpiDoc Editorial restoration](https://epidoc.stoa.org/gl/latest/trans-restored.html)

使用带默认 TEI 命名空间的 TEI/text/body/div（type=edition）/ab 封装。以 `python -B lapidary.py own.xml --out own-proof` 运行以下正文。

```xml
<lb n="1"/><supplied reason="lost"><expan>co<ex>n</ex>s<ex>uli</ex></expan></supplied> <num><supplied reason="lost">I</supplied>V</num><lb n="2"/>A<choice><abbr>PR</abbr><expan>P<ex>rae</ex>R</expan></choice>B<lb n="3"/>C<gap reason="lost" quantity="3" unit="character"/>Z<lb n="4"/>
```

重开第 1 行为 `◇V`、`[co(n)s(uli) I]V`，第 2 行是 `APRB`、`AP(rae)RB`，第 3 行两栏均保留 `C⟨lost 3 char⟩Z`，第 4 行两栏保留空行 ∅。Proof.walk、render、outputs 分别处理行界、双栏符号与证据行。作者套件 `python -B -m unittest discover -s tests` 实跑 13/13 通过。

## 需修订的尾字跨行错位

同一封装内输入 `<lb n="3"/>C<hi rend="tall">Q<lb n="4"/>S</hi>V<lb n="5"/>W`。冻结版返回 1，diagnostics.tsv 正确定位未知 hi。但第 3 行显示 `C⟪review⟫V`，下一行直接为第 5 行 W，lines.tsv 没有第 4 行。V 在 hi 结束后的普通尾文，且已跨过无歧义的第 4 行标记。未知子树被跳过，导致两栏与行地址都误归属。建议无歧义包裹内保留 lb 与待审占位；含分支时若不能确认行界，应将后续行位不确定明确标出。复验应使第 4 行存在，V 在该行、第 5 行 W 保留，同时保持 hi 的诊断。

另在第 2 行的 marks.tsv 中，choice 内容直接拼为 `PRPraeR`，仅给 choice 地址。两栏投影正确，可将 abbr 和 expan 的证据分别标明，便于编辑用清单追踪。
