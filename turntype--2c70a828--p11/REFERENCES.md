# 比较与来源

2026-12-02 UTC 通过网页读取下列原始资料。仅参考工作方法和能力，未复制字稿、图形、字体文件或程序代码。

|参照与实际阅读处|观察到的能力|本作的选择和差距|
|---|---|---|
|John Langdon，《Biography》和《Interview》，访谈问题 2、4、5|作者描述半周旋转的常见读法，谈到在两种读法及形式美之间做判断，而且会舍弃不易读的尝试。|让两种读法同时可见，保留作者判断。方格设计能精确编辑每个像素，缺少其手绘曲线和多字合字自由。网页字稿受作者版权保护。 [Biography](https://www.johnlangdon.net/biography/) · [Interview](https://www.johnlangdon.net/interview/)|
|FontStruct 首页 FontWhat 与图库说明|用几何组件拼出字型、生成 TrueType 字体、克隆和变化已有字体。|借鉴用几何模块制作可交付作品的流程。本作给出字对模版和可再编辑工程，导出单张名签，未实现完整字体度量、字符集或图库。 [FontStruct](https://fontstruct.com/)|
|Piskel 首页 Live preview、导出与离线使用说明|画精灵时能实时看预演，支持 GIF/PNG 等导出，同时提供离线版本。|借鉴逐像素修改时的实时结果，采用当前方向和相反方向的预演；只处理单色字版，没有多帧、多层、颜色调色板。 [Piskel](https://www.piskelapp.com/)|

工作流证据来自创作者公开访谈和工具官方功能说明。本版由此推断，转动实体纸签前若能对照两个方向，有助于找出需要修整的笔画；没有针对本应用做用户访谈或可读率统计。MOM / WOW 与 NO / ON 的格图、独立 A–Z 引导字模、纸签装饰、图标及界面均在本项目中自制。词本身是常见词，未主张首创这些词对。

运行代码使用浏览器原生 HTML/CSS/JavaScript 和 Python 标准库，无第三方打包依赖或数据。页面通过系统字体栈显示控件，不分发字体文件。复验使用 Python Playwright（Apache-2.0）、Chromium（BSD 与其第三方组件许可）、Node.js（MIT 与其第三方组件许可）；这些工具均不随项目分发。
