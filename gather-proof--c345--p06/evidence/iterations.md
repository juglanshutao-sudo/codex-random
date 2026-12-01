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
