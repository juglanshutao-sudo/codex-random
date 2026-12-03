# 参照与版式取舍

阅读时间为 2026-12-02 UTC。本作的站名、路线图、字序、文本、布局与程序均为原创。实物资料只用于理解原理，未复制其图版、机身商标、字体文件或音频。

| 参照 | 读到的具体内容 | 本作据此作的取舍与差距 |
| --- | --- | --- |
| [Solari Cifra 3，设计方](https://www.cifra3.com/en/) | Gino Valle 的小钟把白字分在黑色水平叶片上。原厂描述了装配顺序与电机驱动字滚。 | 中缝穿过字面，字面从固定齿序读取。数字钟按时间周期工作，本作六轮分别等待或前进；没有仿制原尺寸、声响或电路。 |
| [MoMA 对 Solari 航班板的实际编程记录](https://www.moma.org/interactives/exhibitions/2011/talktome/blog/2011/09/hacking-the-solari/) | 原板先改变上五行，再改变下四行。馆方把展览消息埋在日常航班信息中。 | 从一次正常改站引出私人的票背留言。消息取自出发到抵达的连续机械行程。仅保留一行六列，因此能逐齿核验。 |
| [Vestaboard 的字块开发记录](https://www.vestaboard.com/customer-updates/bitproduction) | 单块由自己的轮与电机驱动，64 个叶片循环，有止动位置。 | 检修台可独立观察某列的当前、下一个、回绕齿位。每列缩到十二个字符以便完整检视；不兼容该产品的编码或控制协议。 |

按 [固定版设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md) 和 [视觉语言](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md) 比较四种组织：

| 方向 | 主体和动作 | 取舍 |
| --- | --- | --- |
| 候车室实景 | 远景中悬挂字板，靠近后拨动 | 气氛强，六列在手机上会太小。 |
| 拆开的检修桌 | 六只转盘并排展开，外圈刻字 | 易验方向，同时读取六个中心字需要跨越很长的视线。 |
| 售票员日记 | 从一页票根逐行展开故事 | 纸本阅读自然，读者会先看到注释，忽略机械运动。 |
| 沿河支线行车通告（采用） | 主板占据宽区，侧栏以纸图和一则观察交代此刻，检修在下 | 宽屏同时读自述与地理位置，窄屏先给操作。保留日记式的短文与可裁纸卡。 |

纸色底、暗绿黑字板和暗朱红操作色。有衬线中文大字区分故事标题，数字帧号及字板用无衬线和等宽回退字体。初始静止不自动播放，触控操作与键盘焦点均可到达。减少动态效果关闭字面过渡，逐帧与停留仍可操作。附图是原创 SVG 地形示意，以水线、等高线和两站交代临时改站的空间关系。

V3 追问了 Vestaboard 单块独立电机带来的一个具体后果：快轮在等，慢轮能让整行留言失去共同窗口。V1 的手拨台只显示一列，无法看出延迟影响其他列的可读时刻。V3 从两个真实停点之间提取全部六列的起点与齿数，允许推迟一只电机，在相同截止时间内比较可读拍数。这个模型用于研究作者编排的十二齿字环与固定截止，不代表商业硬件的调度法。

## 可打印 PDF 中的字体

使用 pdffonts 核查随附 PDF，嵌入的子集包含Noto Sans CJK SC 常规与粗体、DejaVu Sans Mono 常规与粗体，以及 Liberation Sans 粗体。网页依赖设备字体。以下保留生成环境所用 Debian 字体包的版权和许可原文。

- [fonts-noto-cjk](licenses/fonts-noto-cjk.txt)
- [fonts-dejavu-core](licenses/fonts-dejavu-core.txt)
- [fonts-liberation](licenses/fonts-liberation.txt)
