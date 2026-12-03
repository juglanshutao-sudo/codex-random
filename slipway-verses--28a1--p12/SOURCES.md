# 参照、需求依据与材料

|参照及实际定位|观察到的能力|本作落实与差距|
|---|---|---|
|[法国国家图书馆的作品记录](https://data.bnf.fr/fr/ark:/12148/cb12457215f.pdf)，第 1 页，作品年代 1961|十张母诗、十四条等位横带可以独立翻动，得到十的十四次方首。这份记录可核对结构和年代。|保留等位整行、留脊书叶，缩成四乘六；舍弃十四行诗的韵式和规模，换取每个组合都能以六位数字口述、按位定位、双向核验。|
|[Electronic Literature Collection 的 Taroko Gorge Remixes 编辑说明](https://www.collection.eliterature.org/3/collection-taroko.html)，正文第 2–5 段|有限词集不断重组，读久了会察觉词汇约束；改编者更换词组而沿用生成程序。|这里的限定词汇出自一间船厂，替换单位扩为完整句子。选择归读者控制：能固定前五行、只换最终动作，再按码重读。没有实现自动滚动或词组生成。|
|Smithsonian Libraries 的[展件记录](https://library.si.edu/digital-library/exhibition/paper-engineering/new-notablethe-falshood-external-appearances)及[馆方图文](https://blog.library.si.edu/blog/2009/10/06/new-notable-popups-movables/)|约 1790 年的英国 harlequinade 随翻片逐次揭出下一幕，受到舞台换景启发。展件直开遭站点拦截，另核对馆方同题全文及 [机制图册第 13 页](https://www.sil.si.edu/pdf/paper_engineering_lesson_plan_final_rev.pdf#page=13)。|保留手翻局部就能改变情节的时序，让六处可以各自翻回。纸面各条留足 24 毫米书脊；本作没有复刻馆藏插图和剧中人物。|

需求依据是以上可核查的翻条、持续重组和手动揭示三种真实阅读机制，未做船厂田野访问或读者访谈。原诗、船台与画面均为本项目原创的文学虚构。数字木刻的构图、双色刀痕、滑道透视和随机种子在 [生成源码](tools/woodcut.py)。诗稿用 [UTF-8 JSON](corpus.json) 保存，所有屏幕文本和可剪纸叶均以此作为来源。

可剪 PDF 在本机从 Noto Serif CJK SC 字形提取并转成 TrueType 小字库，随 PDF 嵌入；字体资料和 OFL 见 [随附声明](assets/FONT-LICENSE.txt)。网页沿用读者设备可用的中西文字体，不发远程字体请求。藏书票示例由 Chromium 打印，也含系统字形子集。相关 [字体上游](https://github.com/notofonts/noto-cjk)。
