# 使用场景与对照

2026-12-01 阅读了下列三个官方页面。仅 CFITSIO 共享库在本机实际运行。ftchecksum 与 Astropy 的功能描述来自各自文档。

|参照与真实需求|本项目如何回应|仍有差距|
|---|---|---|
|[NASA FITS Checksum Keyword Convention](https://fits.gsfc.nasa.gov/registry/checksum.html) 记录了 NOAO 的 “Save the Bits” 归档实践以及多个天文台的实际使用。[登记说明 PDF](https://fits.gsfc.nasa.gov/registry/checksum/checksum.pdf) 明确数据区、整单元、负零和可缺省的关键字。|从原始大端字与完整填充块开始累计；数据和与总和各有独立状态。|一补和会漏掉某些变化，例如两个完整 32 位字换位。要核实来源或整份文件的完整性，还需归档方的外部清单。|
|[HEASARC ftchecksum](https://heasarc.gsfc.nasa.gov/docs/software/lheasoft/help/ftchecksum.html) 面向归档和流水线，逐 HDU 检查，并允许清单输入、批量更新。|支持只读的单文件、标准输入和多文件审计。JSON 给出边界、声明值、实测值和位置。|保留原 FITS 数据，多文件模式提供逐文件报告与批次状态。|
|[Astropy 的 FITS 校验章节](https://docs.astropy.org/en/stable/io/fits/usage/verification.html#verification-using-the-fits-checksum-keyword-convention) 说明如何用 checksum=True 核验，以及缺少关键字时可正常打开。|直接报告缺失与未定义，两者均影响归档验收退出码。|Astropy 可读写更广泛的数据格式，提供卡片语法、顺序检查和修复模式。本项目只检查影响物理边界与校验的字段。|

项目自行合成了演示 FITS，用 CFITSIO 的 ffgcks、ffesum 和 ffvcks 获取独立参考。没有复制外部算法源码、数据或页面正文。
