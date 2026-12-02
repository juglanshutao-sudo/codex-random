# 失落的字幕卡 · Intertitle Splicer

修复一卷字幕遗失的原创默片。你在检片窗看前后两镜，在纸本校对桌上挑一条底稿，读出残损的词，最后说明这句话出自哪份档案。镜头不换位；更换一张卡就能改变同一卷胶片的意思。适合爱看默片、喜欢从物证推理故事的玩家。

![检片窗与字幕校对桌](evidence/desktop.png)

## 入场

从本目录运行以下命令，然后打开终端显示的端口对应的本机网址。也可以把目录放入已有静态网站，以本目录的 `index.html` 为入口。游戏无需构建、安装 JS 包或访问外站。

```sh
python -m http.server --bind 127.0.0.1 8000
```

试玩地址为 `http://127.0.0.1:8000/`。受管理浏览器可能限制直接访问本地文件。缩放物证、校对、存储与放映均可在本机完成。作品特意采用纯无声放映。

- 顶栏可在《雾港来信》《天台的回信》《纸月亮》之间切换。每卷含四个固定镜头、三处缺口、三份互不相同的档案。
- 先放映缺卡原片，或用镜头缩略图逐格查看。点击“放大物证”细看灯孔、篮中物件、吊绳等实物。“对照前后镜”会同时打开某张卡前后的镜头及其文字描述。
- 在缺口选择底稿和缺字。打开档案后可直接引用到当前卡槽。若决定自行补写，换到“补写”写 1–64 个字符，系统会为你署名。
- 装完三张，放映修复版。每格可以暂停、继续、回看和手动前进。自动放映时，每个镜头停留 4 秒，卡片每秒最多约 5 字，最少 4 秒。减少动态效果的设备使用静帧放映。
- 映后可从具体的反证跳回镜头与档案，改剪或重放。导出 WebVTT 字幕及逐卡 JSON 证据清单，后者记录引据、前后镜和争议。草稿按卷自动保存在当前网址的浏览器存储中，清理站点数据会移除草稿。

直接观看示例：[《雾港来信》28 秒修复版](sample/harbour.webm) · [该版字幕](evidence/example.vtt) · [该版证据清单](evidence/example-ledger.json)。示例片在第二个缺口插入修复者的原创句，另外两张来自片中虚构档案。播放器支持 VP9/WebM 即可离线观看。

## 判读和重复游玩

故事、片中年份及“馆藏”均属虚构。底稿的主句与缺字分别表示一个可检验的主张；每处还要求前镜的起始条件成立。证据表按镜确定可见的事实，档案支持对应的底稿来源。例如，渡船离岸时的灯窗能为“解缆”提供时间线索，却不能证明是乘客还是货物上了船；后一问题还要看随后人和邮袋的位置并核对收条。

| 映后评语 | 触发依据 |
| --- | --- |
| 原稿有据 | 三张均按底稿校对，前镜条件、后镜事实和各自档案全都相合。 |
| 诚实补写 | 至少一张声明再创作，其余据稿卡均有支持。放映画框、WebVTT 和证据清单都留有声明。 |
| 剪接有疑 | 任意一张据稿卡的文意、读字或引据有冲突。逐项附镜号和建议回查的档案，优先于补写评语。 |

自由文本只登记作者与字数，不自动判断语义是否符合虚构史实。同一句文字若以“补写”提交，就保留再创作身份。未完成三张卡的版本不能试映。三个卡槽均可随时回改。完整作答键在 [模型测试](tests/model.cjs) 中，试玩不必先阅读。

## 设计记录

实际读取 codex-designer 的 `feat/codex-wish-native` 固定提交 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`，分别检查 [SKILL.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md)、[设计推演](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md) 与 [视觉检查](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md)。

| 组织方式 | 操作焦点与取舍 |
| --- | --- |
| 影院银幕 | 以满屏短片开场，碰到缺口才切入标题卡。放映沉浸感好，但同时核对两镜、档案、底稿需频繁切屏。 |
| 胶片接触印相册 | 把四镜和三卡摊成横向接触印样；时序直观，手机七个物件过长，细小物证需要频繁缩放。 |
| 档案抽屉 | 以三份文献为主导航，把有关镜头放在抽屉页边；检索快，但容易靠对词完成谜题。 |
| 检片窗与校对桌 | 桌面一侧看连贯镜头，另一侧逐词选读和注明出处。选此方案，以图像作为入口，档案只在有疑问时翻开。手机叠排并在卡旁提供一键对照。 |

稳重的墨绿金属边框容纳检片、暖白纸页容纳编辑；砖红标正文层次，黄铜边框和文字打勾表示选中。中文标题用宋体，操作用黑体，镜号用等宽字与中文回退。桌面标题随宽度缩放，正文 14–15px，手机选项主要控件约 40px 高。键盘可依次访问所有按钮和原生选单；切换卡片后恢复焦点，原生对话框支持 Escape，放映可以暂停。所有影片由真实可暂停的短循环组成，海面、渡船、方布、吊篮和纸月亮随各镜改变。

两项难点是跨镜证据与再创作的追踪。模型分别核验前镜条件、后镜主张、缺字和来源；放映与 VTT 使用同一个序列，JSON 使用同一次判读结果。作品中规则的可达性可由程序核查，尚未进行真人难度或阅读速度实验。与本库“倒片室”类项目的区别在于原镜顺序固定，手上可改的单位是文本、读字和出处。

## 参照与素材

- Film Preservation Society 记录了 Biograph 项目从纸印本、版权档案、剧本和现存胶片寻回字幕，并把新造卡的机构标志直接放入帧中。本作把多源取证与在帧署名做成判读规则及导出内容。[Finding Correct Intertitles](https://www.filmpreservationsociety.org/posts/finding-correct-intertitles)
- Chaz DeSimone 说明以手稿原文复刻字卡，以及结合多个残存版本分析剧情后重写缺卡的区别。本作相应设置“据稿”与“补写”两种工作方式，保留作者选择。[Titles & Intertitles](https://www.silentcinemasociety.org/titles/)
- Eye Filmmuseum 说明字幕可交代时间、关系与因果，也介绍了由放映商自行插卡到制作公司提供现成卡片的变化。本作以三种不同来源和固定镜头间的插卡体现这些差别。[Intertitling](https://filmdatabase.eyefilm.nl/en/collection/film-history/article/intertitling)

**素材归属。** P10 为此项目新作三部微型剧本、九份档案、全部台词、12 幅分镜、每镜六幅曝光、装帧和版面。灯塔、船、邮袋、天台、布旗、绞盘、窗扇、吊篮、舞台、幕布、纸月亮及颗粒纹理均以原创几何和确定性纹理绘成，[绘制程序](tools/illustrate.py) 可重建 VP9 和 WebP。无音轨、无人声、无采样音效。没有复制三份参照的原文卡面、图像、影片或商标。界面调用设备字体；样片使用系统安装的 Noto Serif CJK（SIL Open Font License 1.1）栅格化标题，仓库未附字体文件。项目资产与代码沿用所在仓库的权利声明。

## 实现、验证与版本

浏览器运行原生 HTML/CSS/JS。独立数据集 [reels.js](reels.js) 记录可见事实、卡种与档案，[engine.js](engine.js) 校验并生成放映序列和字幕，[app.js](app.js) 处理交互、本机存储和证据导出。Node 只用于模型验证；Playwright、Pillow、NumPy、FFmpeg 只用于复验、制片或重建美术。

```sh
node tests/model.cjs
python tests/browser.py
python tests/media.py
python tools/print_sample.py evidence/example-ledger.json sample/harbour.webm
ffprobe -v error -count_frames -show_entries stream=codec_name,width,height,nb_read_frames -show_entries format=duration sample/harbour.webm
```

浏览器测试用独立空资料环境、随机本机端口和默认 `/usr/bin/chromium`，可设置 `CHROMIUM` 替换。使用 `--capture` 会更新本地截图和从 UI 下载的示例文件。重建素材用 `python tools/illustrate.py`；重排成片需要支持中文的系统字体，可向渲染器传入 `--font <字体文件>`。

| 阶段 | 目标、实际交付与结果 | 遗留或边界 |
| --- | --- | --- |
| V0 规则试验 | 先做剧本证据表、单卡规则与序列输出；以三卷独立答案键逐一更换文意、缺字和来源。每卷三个槽共有 33 个单槽冲突，全部返回具体镜和档案。预设、补写、矛盾及未完成均可到达。[原始 stdout](evidence/v0-model.txt) | 此阶段只证明有限规则的一致性，尚未验证物证能否在画面上被看见。 |
| V1 可玩短片 | 加入前镜必要条件、十二段短循环、三份结局、物证放大、前后镜对照、可暂停的放映、逐卷保存与 VTT/清单输出。真实 Chromium 从空白档走过三卷全部九条结局，并在 390×844 触屏从查证到映后完整走通；篡改前镜事实能推翻表面正确的卡。[模型记录](evidence/v1-model.txt) · [浏览器原始记录](evidence/v1-browser.txt) | 端到端验证使用自动化操作，不是玩家访谈；编辑者自由文本的含义仍由观众判断。 |
| V1 自查和成片 | 实际查看桌面、小屏、放映卡和映后截图；据此补上“卡在两镜之间”的直接入口，并校正画面上窗扇、解缆绳圈与纸月倾斜方向。Pillow 打开十二张静帧，FFmpeg 解码十二段动态及独立 28 秒样片；WebVTT 的三个 4 秒段起于 4、12、20 秒。[镜头输出](evidence/media-decode.txt) · [成片输出](evidence/sample-decode.txt) | 此记录属于制作方自查。独立盲审、V2 修订及参照差距深化等待批次评审。 |

视觉凭据：[桌面全页](evidence/desktop.png) · [390px 窄屏](evidence/mobile.png) · [放映中的补卡](evidence/screening-card.png) · [桌面映后](evidence/verified.png) · [手机映后](evidence/mobile-result.png)。
