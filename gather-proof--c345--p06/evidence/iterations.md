# 迭代证据

## V0 / 独立纸面模型

目标是先反证最易错的背面左右、末帖补白和纸张嵌套。实现 `folio.py` 的拼版器，再用独立折叶扫描核验成书。固定八页样张的四个整面，破坏内张背面时必须报出第 4 页失配。在 1–129 页、六个每帖上限、两种分配策略下逐一验证 1548 组输入，并检查错误清单。实际命令 `python3 -B -m unittest -v test_folio` 的输出见 [v0.txt](v0.txt)。这一阶段仅验证离散页位，尚未验证 PDF 渲染。

## V1 / 书稿与成品

目标是从一份保存的书稿得到可印 PDF。加入实际 PDF 输入、纸张参数、编号纸样、写入完成后再发布目录、逐张清单，以及成品重开审查。实际 19 页输入拆为 3 + 2 张、10 面；最后一个阅读页位补白。导出文件可搜索文字，首张正反面四个标题及号码见 [独立提取的文本](first-sheet.txt)，[实际渲染](first-sheet.png) 中两面页顶均朝上。核对首张后，自动测试检查所有版位与空白像素。另造偏移裁切框并设置 0、90、180、270 度旋转，复开 Letter 成品，比较源页与所在半页的实际像素。输入失败、覆盖、清单错误和 PDF 摘要失配也被测试。命令 `python3 -B verify.py`，见 [v1.txt](v1.txt)。纸张没有在实物打印机上输出，独立复审另行记录。

生成保存件所用命令如下。新的输出目录名可自由指定。

```sh
python3 -B sample.py /tmp/walk-notes.pdf
python3 -B gather.py make --pdf /tmp/walk-notes.pdf --sheets 4 --out /tmp/press-proof
python3 -B gather.py check /tmp/press-proof
python3 -B render_proof.py /tmp/press-proof/print.pdf /tmp/first-sheet.png
pdftotext -layout -f 1 -l 2 /tmp/press-proof/print.pdf /tmp/first-sheet.txt
```

## V2 / 修复会被错误印出的内容

独立评审在冻结版本 `faa4f1cf3a67bd33edd263aad91860c47375780c` 用正文 BASE 和四个 FreeText 批注发现缺陷。旧版不经筛选就平面化，隐藏批注与屏显专用批注会出现在纸上。重做该反例，修正后从成品重新提取的三行内容仅为 BASE、PRINT_VISIBLE、PRINT_ONLY。再次用包含表单控件的原创靶标复现，旧版误印 7 个对象，每个测区都有 76 个深色像素。实际改动在 `prepare_print_objects`，它在平面化之前读取每页原始批注对象、筛选或规范其印刷标记，且仅修改内存里的副本。遇到无法保真的可打印对象即报错并中止该作业。

依据 ISO 32000-1 表 165，Hidden 优先于 Print，NoView 控制屏幕显示，Invisible 对无法识别的自定义子类型生效。修复后 FreeText 与 Widget 两列各自都保留 4 个、排除 3 个，另排除 1 个带 Invisible 的自定义对象。每个应印区域均量得 76 个深色像素，7 个排除区都量得 0。[独立 Poppler 渲染结果](visibility/poppler-sheet.png) · [逐区像素](visibility/pixels.json)

## V3 / 从原稿追溯印刷审查

把针对 PDF 内部对象的分类结果加入清单，并绑定生成时读取的那份原稿字节摘要。新增 `check --source`，从原稿重新审查各子类型计数。测试指定错稿以及人工改动 Widget 已印计数均返回失败。独立渲染器与源文件检查分开，避免仅凭工具自己的汇总判断隐藏批注是否印出。原十九页样刊的成品摘要仍为 `50f145c5c35887d8bec818dac63bf96adf889437caace031a9a523fe4c674dbf`。用 `python3 -B verify.py` 可重新生成全部测试材料并与像素标准比较，需要 Poppler 的 `pdftoppm`。[全量运行输出](v3.txt) · [实际作业输出](visibility/job.txt)

```sh
python3 -B print_fixture.py make /tmp/flags.pdf
python3 -B gather.py make --pdf /tmp/flags.pdf --paper letter --out /tmp/flags-press
python3 -B gather.py check /tmp/flags-press --source /tmp/flags.pdf
python3 -B print_fixture.py read /tmp/flags-press/print.pdf /tmp/poppler-proof
```

当前范围为静态纸面和有固定印刷外观的受支持批注。动态 XFA、需重建显示的表单、包含可选内容图层的稿件均会报告不支持。物理打印机进纸方向仍须实际试样校准。作者完成复现和修正，独立复验由批次评审单独记录。
