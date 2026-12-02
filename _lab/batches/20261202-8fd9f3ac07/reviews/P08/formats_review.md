# P08 字模点验 · 独立格式评审

签署人 `/root/formats_review`，2026-12-02 UTC。受审提交 `4a524cfea51e2addd2262dd490d591868ad2e4ac`。从 Git 单独解包，产品代码和样例由 P08 作者提交。复验使用 CPython 3.12.14 及系统 FreeType 2.13.3。

## 字库、需求和验算

X.Org 原发布包 SHA-256 为 `79abe361f58bb21ade9f565898e486300ce1cc621d5285bec26e14b6a8618fed`。逐字节核对包内 5x7.bdf、COPYING 与随附版本相同。U8g2 实际公开的 drawGlyph、isGlyph 与 PBM 导出 API 分别对应基线画字、查询当前字库和交付像素。U8g2 还限定其 Unicode 范围，软件端 BDF 验收只能说明所选字库与坐标。Adobe 规范 §3.2 描述 BBX、DWIDTH 与从高位开始的行位图。[U8g2 API](https://github.com/olikraus/u8g2/wiki/u8g2reference#isglyph) · [Adobe BDF](https://adobe-type-tools.github.io/font-tech-notes/pdfs/5005.BDF_Spec.pdf) · [X.Org 原包](https://www.x.org/releases/individual/font/font-misc-misc-1.1.3.tar.xz)

项目目录中运行 `python -B -m unittest discover -s tests -q` 得 4 项通过，`/usr/bin/python3 -B tools/oracle.py` 逐像素核对两个 64×32 校样通过。我另外从同一归档提取 9×15 BDF，通过正式 CLI 传入 UTF-8 BOM、CRLF、空行、拉丁扩展、希腊字母、汉字和非 BMP 字符。屏幕 37×25、x = −3、首基线 5、步长 9。用独立 FreeType 逐字获取行进和墨迹，按屏幕宽度打包，并在删除字体和文案后重开校样。可从项目目录运行 `/usr/bin/python3 -B path/to/font_oracle.py font-misc-misc-1.1.3.tar.xz`。[复验脚本](font_oracle.py)

~~~text
partial-byte PBM SHA-256 d7fdfcd8c76dda2bc5f9b90558795fc86002ca5542358ff26aa54e1383e1d6fe
chars/covered/missing 13 11 {'U+1F4DA': 1, 'U+732B': 1}
advance/clipped [(36, 57), (0, 0), (36, 4), (27, 49)]
one changed visible pixel, show exit 0
impossible covered count, show exit 0 ['字形覆盖 20/13 次，10/12 个不同字符']
~~~

## 归档可靠性与待复验

**中等影响。** 修改独立试样首个可见像素，原文案及字体 SHA-256 保持原值，再执行 `show proof.json --pbm proof.pbm`，命令成功并交付不同位图。单独将 covered 改为 20，字符总数保持 13，命令仍成功。传输或人工修改归档后，接收者据此复核翻译可能看到与结论相冲突的图像或覆盖数。应让新生成的归档能够检出意外变更，至少核对可由逐行逐字明细推导的统计，说明旧归档的保证。复验需分别改动一个真实像素、统计和正常存档，检查退出码、错误原因及原有 PBM 的完整性。该问题不影响上述原始校样的几何结果。

进一步打磨可量化同屏两个校样的缺字及变化像素，使译者看到每次文案修订的实际影响，或者针对设备实际启用的字形范围做子集复核。无实体屏幕实测。

## V3 冻结提交复验 · 通过

签署人 `/root/formats_review`，2026-12-02 UTC。重新从 `be7df021df45b5f77063b5b0bd2016ca8260b4bd` 解包。原 FreeType 9×15 字形及 37×25 非字节整宽 PBM 的 SHA-256 与 V1 相同。单个可见像素被改、覆盖数改为 20/13，两案的 show 退出码均由 0 变为 2。11 项项目测试通过。

另在 13×12 屏上排有负边距的 f 字形，前后稿有汉字、空格和两行文字。删除文案后，用 Pillow 的二值 XOR 独立核对 diff 导出的每个像素。9 个变化点为 +3、−6，范围 [0,1,11,11)，反向严格比较返回 3。另把非法 covered 重算封签后再次送入 diff，仍返回 2，既有输出未变；旧版 panel.json 解出的 PBM 与 V1 成品字节相同。原归档可靠性问题已闭合，历史格式缺乏像素摘要的限制已告知用户。复现命令为 `python -B path/to/diff_replay.py`。[新增独立验证](diff_replay.py)
