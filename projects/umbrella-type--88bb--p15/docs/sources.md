# 三个参照与素材来源

2026-12-01 实际阅读以下公开文档。公开工作流程可以证明逐字动画与平铺校样是现有实践。将二者连接到一套机械字幕是项目的创作判断，没有进行用户访谈。

| 参照与所见 | 本项目采纳的具体能力 | 交付与边界 |
| --- | --- | --- |
| [Adobe After Effects · Animate text letter by letter](https://www.adobe.com/learn/after-effects/web/animate-letter-by-letter) 以及[逐字选择器文档](https://helpx.adobe.com/after-effects/desktop/animating-text/text-animation/animating-text.html)。教学演示逐字范围控制。 | 将整行分为有顺序的字符，调节展开方向与节拍并查看中间帧。 | 是一维次序、位置、透明度和字号的专用谱面。透明序列可交给合成工具；本次没有运行 After Effects 或验证专有工程互导。 |
| [Earnshaw 与 Bly · Umbrella frame, US5086797A](https://patents.google.com/patent/US5086797A/en)。阅读关于伞顶、径向伞骨、滑套与撑杆的技术说明。 | 两侧内杆和撑杆在滑套行程下闭合；用数值结果证明定长。 | 真实伞架提供拓扑参照。额外的两根外杆采用原创建模的固定角传动。测试由程序完成，没有制造实物。 |
| [ImageMagick · Montage](https://imagemagick.org/montage/)。阅读平铺、边框和图像标签的命令示例。 | 精确按帧排列、标注时间和序号，使创作者能在纸面追溯动画位置。 | Pillow 实现按表抽样的总表、每 24 帧分页的整段校样；导出测试与 GIF 中对应帧的像素比较。 |

使用 Codex Designer 的 Wish 工具选择、设计收敛、视觉工艺和动态杂志参考，阅读后比较四个方向；按主机制重新设计了纸伞而非复制示例页面。实际使用 Python、Pillow 的 FreeType 排版、GIF 编码与 PNG 保存。参考程序化视频的“谱面驱动、重复渲染、检查成片”工作方式，没有安装 Remotion、调用生成式图像或复制现成动图。

中英文字幕、雨滴、伞面织纹、折线、柄部、时间曲线和拼版由项目代码或原作谱面生成。使用本机 URW Bookman Demi Italic（URW Base 35，AGPL-3 带字体例外）、DejaVu Sans Mono（Bitstream Vera 与 DejaVu 公有领域修改）、Noto Serif CJK（SIL Open Font License 1.1）。许可从本机 Debian `/usr/share/doc/fonts-{urw-base35,dejavu-core,noto-cjk}/copyright` 核对；没有随项目分发字体文件。Pillow 使用 HPND 许可，依赖通过 requirements 安装。
