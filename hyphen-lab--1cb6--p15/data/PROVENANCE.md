# 数据与模型来源

|文件|直接来源 / 生成方式|SHA-256|
|---|---|---|
|ushyphex.tex|TeX Live 的 `tex/generic/hyphenex/ushyphex.tex`。标注来自 TUGboat 编辑汇集的美国英语例外。2021 TeX Users Group 许可自由使用、修改及分发。|9392bd6e14b2f34ebc31d2ba4eddb7d1266bf563bfd89c6161f63cfd7f00ef5c|
|hyphen.tex|TeX Live 的 `tex/generic/hyphen/hyphen.tex`。Plain TeX 模式表，按原文件首部条款原样随附；修改本文件后发表须改文件名。|2c18acdc04c1a066aeb1759905e7ca449f0616c314b5ed6aebe55b9d4a89b8d4|
|model.json|`python -B hyphen_lab.py train --output data/model.json`，未加入任何本社或外部标签。|25cb4997070af33aeb6f4e815b5df979452ff7a612a4502e7ce84e4c55c57e5e|

完整出版标注用于切分、训练和审计，各样本的监督信号只来自其所属分区。TeX 基线只加载基础模式与其自带的例外，不加载 TUGboat 增补例外。公开 `lookup` 可人工核对测试错误，评估函数不会调用查询接口。[hyphenex 包](https://ctan.org/pkg/hyphenex) · [Plain TeX](https://ctan.org/pkg/plain)
