# 五作离线体验包

一次下载即可画一张流动的像素画、完成三种棋局，或听房间怎样改变同一个元音。需要 Python 3 和现代浏览器。解压后，运行这五项作品只访问本机，无需安装 JavaScript 包。[直接下载 ZIP](browser-pack.zip?raw=true) · [查看项目导览、原始素材与完整实验](SHOWCASE.md)

## 开始体验

下载到本机后，在 ZIP 所在目录执行以下命令。也可先用系统自带的解压工具解压，再进入含有 `index.html` 的目录执行最后一条命令。

```sh
python3 -m zipfile -e browser-pack.zip browser-pack
cd browser-pack
python3 -m http.server 8000 --bind 127.0.0.1
```

打开 `http://127.0.0.1:8000/`，在目录页点作品名。终端按 Ctrl+C 可关闭服务。如 8000 已被本机程序占用，把命令与网址中的端口一起改成可用端口。

| 作品 | 从目录页进入后可以试什么 |
|---|---|
| 流色印版 | 在「打开」中载入该项目 `samples/night.cycle.json`，观察霓虹色带，点「导出帧表」。完整循环有 48 帧，ZIP 内含 PNG 和时序表。 |
| 芽线棋桌 | 打开「残局册」选择「一叶终手」。切到「点按」，点 A、B，再使用中点种植。可回看赤墨走出的最后一手。 |
| 四角归王 | 在「新棋局」中选择「合上围城」，同屏模式下从 F10 走到 F8。观察攻方闭合的八格围线。包内另附可导入的 `evidence/ring-game.json`。 |
| 环轨吃子 | 初始残局中点 C5，看 B5 经外环抵达 C5，再确认吃子。用棋谱回看路线，也可导入包内 `evidence/local-match.json` 重放完整同屏对局。 |
| 回录之室 | 载入该项目 `samples/door-original.wav`，选择第八代，按对听按钮。听完可导出原声与各代组成的 WAV 节目。 |

## 包的来源与核对方法

本包共 387,961 字节。35 个运行文件和示例逐字节取自指定提交，保留项目内原路径。包根另含导航页、浏览器图标和 35 行文件摘要清单。打包时按路径排序、保留原数据、固定成员时间及权限，采用 ZIP 存储模式。无需携带仓库里的其他项目或截图。[冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/7c651ea70ffbbded5de4714ff1230cfdf1478aa9) · [可复现打包与检查脚本](browser-pack.py)

整个 ZIP 的 SHA-256 为 `cc9ce8ef2ae7a1071218a8f236a564b89596af32482c384dcc6acc7f32366b1e`。在下载目录核对第一项摘要，在解压目录核对第二项。第二条适用于提供 sha256sum 的系统。

```sh
python3 -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('browser-pack.zip').read_bytes()).hexdigest())"
(cd browser-pack && sha256sum -c SOURCES.sha256)
```

从含冻结提交的仓库副本进入本批目录。在此重建归档，输出到另一个文件，比较两份 ZIP 即可复核整个包。构建仅使用 Python 标准库及 Git。

```sh
python3 browser-pack.py build /tmp/browser-pack-rebuilt.zip
cmp browser-pack.zip /tmp/browser-pack-rebuilt.zip
```

## 已在解压包上操作的流程

2026-12-03 使用 Python 3.12.14 与 Chromium 156.0.8078.79 实测。复验脚本先按冻结提交重建并比较整份 ZIP 的字节，再将原包解压到空临时目录。浏览器从这个目录的首页逐次进入各作，每作使用独立会话。脚本监听资源请求失败、HTTP 错误、页面异常和控制台错误，并拒绝连接其他 HTTP(S) 来源。

| 作品 | 从界面操作后观察到的结果 | 浏览器观察到的 HTTP 成功响应 |
|---|---|---:|
| P12 | 导入夜景工程、导出、重读 ZIP，PNG 文件头和记录的 48 帧完整循环均符合预期 | 7 |
| P13 | 在一叶终手点按 A 与 B 后种点，棋面显示「赤墨获胜」 | 6 |
| P14 | F10→F8 后显示「攻方胜利」，棋面标出八个围城格 | 6 |
| P15 | B5→C5 的路线得到确认，朱方余两子，棋谱显示 1 / 1 | 8 |
| P16 | 导入本地原声、第八代对听结束、下载并回读单声道 16 kHz、16 位 PCM 节目，共 382,879 帧，含非零样本 | 13 |

五次流程的报错和外部 HTTP(S) 请求均为零。响应数包含进入目录页和作品页，与浏览器缓存策略有关。本次复验覆盖桌面 Chromium；实体移动设备上的手指精度和扬声器听感还需相应设备验证。

复验需要 Python Playwright 与可用的 Chromium。在已有这两项的环境中执行下方命令。可用环境变量 `CHROMIUM` 指定本机 Chromium 可执行文件。检查期间服务绑定随机回环端口，结束后关闭。

```sh
python3 browser-pack.py verify
```
