# 展示入口独立走查 · 2026-12-03 UTC

走查对象为 `_lab/batches/20261202-b92052a88a/report.md` 中 P10、P11、P12、P13、P15 的项目入口、README 和演示文件。工作副本中的报告首段仍标注“6/16 项通过独立终验”，以下行号对应该版。未参与五项实现。本次单独检查第一次使用所需的入口，未评定五项工程的功能终验。对 GitHub 路由的判定依据是相对链接所指的文件类型及仓库浏览方式；未测试推送后远端页面或媒体内嵌播放兼容性。

## 读者从报告进入时实际发生的事

| 项目与目录 | 读者点当前入口会看到什么 | 可直接采用的改法 |
|---|---|---|
| P10 `two-station-fold--b92052a88a--p10/` | 第 83 行“演示”直接指向 `demo/print.pdf`。解析为 2 页 A4 横向、未加密 PDF。README 第 3、15 行说明实际大小打印及 50 mm 校准。旧图 `evidence/station-pair.jpg` 左边是黄昏灯塔、右边是夜间穹顶，新图 `evidence/movement-comparison.jpg` 的四格直观显示推荐站位如何减少竖条串图。 | 报告标“看站位前后对照 JPG”“下载双页 A4 印张”；自制 PDF 另列 Python 3.11+、先 `python -m pip install -r requirements.txt`，再执行现有命令。用户只打印现成 PDF 时可直接跳过 Python。 |
| P11 `felt-intermezzo--b92052a88a--p11/` | 第 21 行“演示”到 `demo/intermezzo.wav`。实读 WAV 标头为双声道 24 kHz、40.465 秒。README 第 5、28 行的 `demo/triptych.wav` 是 23.617 秒的同乐句三状态，起点分别为 0、8.072、16.145 秒；另有 `demo/after-the-hammer.wav` 与 `demo/held-node.wav` 两份 12.55 秒文件。 | 链接文案“下载全曲 WAV（40 秒）”“下载同句三次对照（24 秒）”。把“保持音量，比较三次句尾”放在对照文件旁。重新合成才需要 Python、NumPy。回听能力取决于访问客户端，给出下载后用本机播放器打开的路径。 |
| P12 `booth-second-cue--b92052a88a--p12/` | 第 5 行“可打开放映游戏”没有链接。第 39 行“演示”进入 `examples/` 文件清单，用户要在多个 JSON 和 WAV 中猜选哪份。`proof/v1/desktop.png` 是月夜灯塔和开始放映按钮，`proof/v3/practice-desktop.png` 是实际的接片排练台和按帧回看控件。README 第 5–9、43–45 行给出可行操作。 | 推荐句直接锚定 P12；在条目分列“看排练台截图”“下载两拍延误回放 `examples/ferry-shifted.json`”“本机开始放映”。本地进入项目目录，执行 `python3 -m http.server 8000 --bind 127.0.0.1`，再开 `http://127.0.0.1:8000/`。新手点 **Begin screening**，按 M 启动、C 换画；另可导入回放，在 **Rehearse join 1** 重做接片。 |
| P13 `sleevecap-walk--b92052a88a--p13/` | 第 91 行“演示”和“实测图”指向同一 `evidence/desktop.png`。原截图显示两条曲线和刀口表，新截图 `evidence/v3-desktop.png` 显示新增配对刀口及拆段后的测量。README 第 62–68 行可找到 `evidence/paired-notch.svg`，适合实际下载打印。 | 保留一个“看添加刀口后的工作台”指新截图，另给“下载 1:1 净缝线 SVG”；本地在项目目录运行 `python3 -m http.server 8130 --bind 127.0.0.1`，开 `http://127.0.0.1:8130/`。选 **Study pattern → Cancellation study**，可立即看见整圈 0 mm 和 2 段超差。 |
| P15 `skew-scope--b92052a88a--p15/` | 第 133 行“演示”指 `index.html`，GitHub 的文件页展示 HTML 源码。旧、新 `evidence/desktop.png` 都能看到 3×3 阵列及单元探针。新版第 2 拍选中 `PE[1,0]`；`evidence/coincidence-t2.txt` 的逐行记录明确写出 k 错位、累加 0→6、最终两份矩阵相等。 | “看第 2 拍逐单元记录”链接该 TXT，“看阵列与探针”链接 PNG。独立列“本机运行”：在项目目录启动 `python3 -m http.server 8000 --bind 127.0.0.1`，开 `http://127.0.0.1:8000/`。点击“首次偏离理想时钟”回到第 1 拍，再点“首个异 k 乘积”回看第 2 拍。可在源码链接清楚标明 HTML。 |

## 实际操作与验证边界

- 先从报告沿相对链接定位，再核对 README、PDF 元信息、WAV 标头、逐单元文本及项目截图。用同一张对照纸打开首次入库的 P10/P12/P13/P15 图片与当前图片。四张旧图提交依次为 `32b5f2d93e1c10e1958bd2dc93ae7fa8ce580c8e`、`e2533133e6649a43fe1960f4ad204382fc97ed2c`、`2d65a6a09d7a73833a587b9ec390861460d998b4`、`c40dfad40b9d326f034efd2e29a864ccbbc4717b`。本次未作真人听评或实物打印。
- 基于各项目目录在回环随机空闲端口实际开静态 HTTP 服务，独立用 Chromium 从根地址进入三个页面，均返回 HTTP 200。P12 点 **Begin screening →** 后开始按钮消失，出现电机/换机操作；P13 选 **Cancellation study**，显示 `+8.00 mm`、`58.00 mm`、`50.00 mm`、`Total +0.00 mm · 2 outside`；P15 默认高亮第 2 拍的 k0/k1，点“首次偏离理想时钟”后变为第 1 拍、`PE[1,0]` 单侧空泡。
- 报告第 11 行虽给出通用说明，项目运行命令仍依赖终端当前目录。可在每个浏览器作品给出从仓库根直接复制的 `cd <项目目录>`、服务命令、地址，以及首次操作。P12 与 P15 同用 8000；若希望用户并排比较可为其中一个示例分配其他空闲端口并同步更新地址。统一报告中的推荐入口宜直接链接项目小节或 README 的开始说明。
