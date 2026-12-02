# Stage ledger

## V0 · Can the geometry disagree with stored bounds?

Predeclared probe in an original binary font: one quadratic with analytically known maximum 750, one point-attached mark extending a 700-unit body by 120 and a nested copy raised 160. Generated eight glyphs with real TrueType component records, reloaded them from disk, expanded the coordinates and compared curve and control bounds. Run `python examples/make_fixture.py && python evidence/v0.py`. Observed 750 vs 1500 for the quadratic and exact 820 and 980 for the composites in [v0.txt](v0.txt). This establishes a way to measure static outlines. It says nothing about positioned marks or rendered pixels.

## V1 · Release triage of a compiled face

Built a CLI with sorted glyph witnesses, Unicode aliases, components, upper/lower deltas, three policies, suggested Win coverage and a worst-case two-line vertical clearance. Added optional CI exit status, full JSON, glyph scope and indexed collections. Shipped an unmodified licensed font, provenance, source comparisons, dated public production workflow, and reproducible test font.

- `python ascenderscope.py examples/DejaVuSansMono.ttf --limit 3` measured 3377 glyphs; 415, 1069 and 415 crossed Win, Typo and hhea windows respectively. See [terminal output](dejavu.txt).
- `python ascenderscope.py examples/adversary.ttf` found two Win witnesses and four in each spacing window. Typo clearance −220 and hhea clearance −160 match independent hand arithmetic. See [terminal output](adversary.txt).
- `python -B -m unittest -v` passed eight tests including exact binary rebuild, cubic CFF, point attachments, two-sided overflow, missing metrics, corrupt input and collection selection. See [test log](tests.txt).

Limits at this stage include variable instances, shape positioning, pixel rendering and family-wide regression. The two-line result is a geometric envelope warning.

## V2 · 字符编码归属

评审发现在只有 Windows Symbol (3,0) 子表的字体中，symbol slots 被误标为 Unicode。专项修正给符号槽独立的 windows_symbol_slots 字段，保留真正的 Unicode 别名；文本输出也标明 Symbol。真实字体和原八项回归外，新增仅符号及混合子表测试，各自检查同一字形的映射来源。

## V3 · 实际两行字形复核

依照 P07 负责人提出的实际光栅验证，主智能体实现独立可运行的 pairproof CLI。比较同一字体、字号和基线下两个水平位置；位图通过 Pillow + FreeType 实际生成，JSON 记录版本、位置、垂直行数及共享像素。两例的 15 行垂直交集相同，真实像素交集从 60 变为 0。11 项测试通过，含 PNG 重开、空白和未编码字符。用于补充轮廓检查，不外推到其他光栅器、整形引擎或 ppem。

## V4 · 保全输入文件

最终复验找到通过 --png 指向字体或其别名就会覆盖输入的错误。现在只排他创建新的输出文件。12 项测试通过，同路径、硬链接、符号链接三个独立案例均拒绝覆盖且输入字节不变。已有图版也须换新路径重新导出。
