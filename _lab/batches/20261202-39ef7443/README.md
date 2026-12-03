# 20261202-39ef7443 · 十六项作品

本批包含四项有独立实验与反例的研究、五项有公开需求依据的实用工具，以及七项面向体验、创作和学习的作品。16 项均已完成 V0 至 V3 或后续修订，并通过独立终审。每项有独立源码目录；下表的运行命令从对应目录执行。研究项目的解释限于记录中的模型、输入与统计条件。

第一次体验可以先玩《火候换班》的第一册，看看同样进热的一拍如何改变两件陶器的交期；也可以打开《折城街》，边改一栋楼的开间边看平面裁线；想先看实验的读者可从《未访峰》的阈值图开始。网页作品的启动方法写在各自说明中，可以在本地使用。PDF、图像、CSV 和研究输出另有直接文件入口。

类别沿用说明书。本批覆盖 A 视觉与交互、B 游戏、C 实用软件、D 创作工具、F 工程与科研、G 基础系统。

|项目与源码|类别|核心体验与实测证据|可体验成果及独立审查|
|---|---|---|---|
|P01 [未访峰](../../../unseen-mode--39ef7443--p01/README.md)|F|让提议分布很少访问次峰。主条件的 100 次实验中，90 次既通过样本内诊断又产生较大区域概率误差。|[展示](../../../unseen-mode--39ef7443--p01/results/threshold-audit/thresholds.png) · [V3 终审](../../../unseen-mode--39ef7443--p01/docs/reviews/README.md)|
|P02 [熵温航线](../../../thermal-transport--39ef7443--p02/README.md)|F|在同一运输预算下换温度。32 次迭代的例子里，温度从 0.03 降到 0.001，归一化可行运输误差中位数从 0.0132 升到 0.0689。|[展示](../../../thermal-transport--39ef7443--p02/evidence/v3/temperature.png) · [V3 终审](../../../thermal-transport--39ef7443--p02/docs/reviews/README.md)|
|P03 [静桥符号](../../../quiet-bridge--39ef7443--p03/README.md)|F|只翻转右侧声包，固定中间弱桥。在给定的噪声与模板设定下，符号误判率从 29.42% 降到 19.11%。|[展示](../../../quiet-bridge--39ef7443--p03/geometry-results/alignment.png) · [V3 终审](../../../quiet-bridge--39ef7443--p03/docs/reviews/README.md)|
|P04 [收缩矩阵的两把尺](../../../shrinkage-score--39ef7443--p04/README.md)|F|对同一批训练样本同时评分。16 维、21 样本、强尖峰的高斯条件下，100 次中 71 次出现 OAS 与交叉验证的排序翻转。|[展示](../../../shrinkage-score--39ef7443--p04/evidence/v4/decision_cost.png) · [V4 终审](../../../shrinkage-score--39ef7443--p04/docs/reviews/README.md)|
|P05 [磁带换面索引](../../../side-index--39ef7443--p05/README.md)|C|把换面后重新归零的卡片时间投到连续母带。15 张样例卡的 120 个连续子段中，独立枚举证实 59 段无法按记录分配。|[展示](../../../side-index--39ef7443--p05/examples/review/resolved.csv) · [V3 终审](../../../side-index--39ef7443--p05/docs/reviews/practical-final.md)|
|P06 [旧图复测簿](../../../map-holdout--39ef7443--p06/README.md)|C|回到原图检查一个看似准确的控制点。波士顿图点 1 单点留出偏差为 2.267 m，同时遮住附近两点后升至 14.544 m。|[展示](../../../map-holdout--39ef7443--p06/examples/boston/review/neighborhood.csv) · [V3 终审](../../../map-holdout--39ef7443--p06/docs/reviews/practical-final.md)|
|P07 [单开关排练簿](../../../switch-rehearsal--39ef7443--p07/README.md)|C|同一串按压按两种扫描速度重放。在 600 ms 模式中把第一次按压提前 1 ms，选格由 help 变为 water。904 个时间替代输入经独立重放。|[展示](../../../switch-rehearsal--39ef7443--p07/evidence/v3-summary.txt) · [V3 终审](../../../switch-rehearsal--39ef7443--p07/docs/reviews/timing-final.md)|
|P08 [边码纪年](../../../edge-year--39ef7443--p08/README.md)|C|用原厂表查询档案片边码。●■● 在德国条目为 1935 年，在美国条目为 2002 年。法德两地十二行原厂表另做了 36 次间距复查。|[展示](../../../edge-year--39ef7443--p08/evidence/border.txt) · [V3 终审](../../../edge-year--39ef7443--p08/docs/reviews/archivist-final.md)|
|P09 [公共宣告剧场](../../../announcement-stage--39ef7443--p09/README.md)|G|删改同一出公开宣告剧，观察每句如何改变各人所知。示例最少删三句才能翻转结局，保留指定签字时穷尽 15 种非空删法均无解。|[展示](../../../announcement-stage--39ef7443--p09/results/bell-cut.txt) · [V3 终审](../../../announcement-stage--39ef7443--p09/docs/reviews/arts-final.md)|
|P10 [谱线窗界](../../../line-window--39ef7443--p10/README.md)|C|按三种测速约定选取谱线通道，并标回观测原道。VLA 3C353 和 HI4PI 的两份主轴数据均经独立核验，支持反向和不等宽分组。|[展示](../../../line-window--39ef7443--p10/examples/hi4pi-fits-report.json) · [V3 终审](../../../line-window--39ef7443--p10/docs/reviews/fits-final.md)|
|P11 [诗篇调指谱](../../../psalm-pointer--39ef7443--p11/README.md)|D|改动重音后从父谱重放修订，听练唱音与等长回唱留白。终审将后半节升七个半音演奏三轮，18 音最大频差 0.215 音分，三个留白窗口均为 24,768 个无声音样。|[展示](../../../psalm-pointer--39ef7443--p11/demo/echo/drill.wav) · [V3 终审](../../../psalm-pointer--39ef7443--p11/docs/reviews/arts-final.md)|
|P12 [三尺列线图](../../../line-of-three--39ef7443--p12/README.md)|D|在三尺纸图上用直尺求值，再反推落尺公差。油墨读数 80–150 mL、目标 ±1 mL 时，中尺可认证偏移约 ±0.205 mm。|[展示](../../../line-of-three--39ef7443--p12/demo/ink/budget/budget.pdf) · [V4 终审](../../../line-of-three--39ef7443--p12/docs/reviews/arts-v4.md)|
|P13 [火候换班](../../../heatwork-relay--39ef7443--p13/README.md)|B|用换层、累积火候、出窑和交期解四册谜题。最短分别为 3、5、6、8 拍；可沿失败回放找到最后能挽回的一拍，实际重走替代路线。|[展示](../../../heatwork-relay--39ef7443--p13/evidence/v3/mobile-fork.png) · [V3 终审](../../../heatwork-relay--39ef7443--p13/docs/reviews/game-final.md)|
|P14 [棋盘上的乘法](../../../margin-counters--39ef7443--p14/README.md)|G|逐枚追踪棋盘乘法中的进位。七乘七中局的一枚原棋可归入值 16 或 32 的终棋，值 1 不可达；正例附可重放棋谱。|[展示](../../../margin-counters--39ef7443--p14/examples/print-cases/seed-1.pdf) · [V3 终审](../../../margin-counters--39ef7443--p14/docs/reviews/arts-final.md)|
|P15 [折城街](../../../fold-alley--39ef7443--p15/README.md)|D|调开角观察侧剖面，将 181 个角度的棱点导出。两栋街屋的完整扫角与独立计算相差小于 0.00005 mm，A4 裁折图实测标尺为 50.000 mm。|[展示](../../../fold-alley--39ef7443--p15/examples/mercer-lane.pdf) · [V3 终审](../../../fold-alley--39ef7443--p15/docs/reviews/visual-final.md)|
|P16 [镜鼓放映所](../../../mirror-reel--39ef7443--p16/README.md)|A|看狐狸画带如何在镜鼓中形成动画，试着调偏画带再复位。八种打印组合检验了 A4 页数和 50 mm 标尺。|[展示](../../../mirror-reel--39ef7443--p16/evidence/registration-demo.png) · [V4 终审](../../../mirror-reel--39ef7443--p16/docs/reviews/visual-v4.md)|

## 在浏览器中体验

下面是研发和复验过程中保存的实际画面。点开即可查看原尺寸。

|火候换班的逐拍复盘|折城街的可测侧剖面|镜鼓里的《月下跃狐》|
|---|---|---|
|[![交期分岔](../../../heatwork-relay--39ef7443--p13/evidence/v3/desktop-fork.png)](../../../heatwork-relay--39ef7443--p13/evidence/v3/desktop-fork.png)|[![房屋剖面与开角](../../../fold-alley--39ef7443--p15/evidence/section-desktop.png)](../../../fold-alley--39ef7443--p15/evidence/section-desktop.png)|[![镜面与画带](../../../mirror-reel--39ef7443--p16/evidence/desktop.png)](../../../mirror-reel--39ef7443--p16/evidence/desktop.png)|

可用 Git 仅取本批的目录。以下流程已在全新检出中实测，取回 16 项。

```sh
git clone --depth 1 --filter=blob:none --no-checkout https://github.com/juglanshutao-sudo/codex-random.git lab-39ef7443
cd lab-39ef7443
git sparse-checkout set --no-cone '/*--39ef7443--p*/' '/_lab/batches/20261202-39ef7443/'
git checkout main
```

在仓库根目录运行 `python -m http.server 8000 --bind 127.0.0.1`，再打开下列本机地址。页面及其绘制、求解和导出代码均随项目提供。

|作品|本机地址|建议的第一个操作|
|---|---|---|
|火候换班|`http://127.0.0.1:8000/heatwork-relay--39ef7443--p13/`|打开第一册，预演一次换架，留意哪件陶器在本拍截止。|
|折城街|`http://127.0.0.1:8000/fold-alley--39ef7443--p15/`|选一栋建筑，改变开角，打开侧剖面测量高度，随后导出 A4 印样。|
|镜鼓放映所|`http://127.0.0.1:8000/mirror-reel--39ef7443--p16/`|播放一轮，再调整画带与镜面的偏位，查看复位距离。|

## 运行与版本回执

GitHub 的 HTML 文件页展示源码。下载仓库后在对应项目目录执行下列命令。Python 及数值依赖按各目录运行说明安装。三个浏览器作品另支持本地静态服务。版本号后的链接是终审复验使用的代码，合入列是实际收到该项目的 main 提交。机器可读的路径与命令见[交付回执](delivery.json)。16 个项目在同一个 main 提交上的目录、索引和文件核对见[远端逐项核验](remote-projects.json)。

|槽位|运行命令|受审源码|合入 main|
|---|---|---|---|
|P01|`python run.py --out run/local`|[006ea998](https://github.com/juglanshutao-sudo/codex-random/commit/006ea998755442fbf19cf1ad8219c34e1734f888)|[d2f727a4](https://github.com/juglanshutao-sudo/codex-random/commit/d2f727a469736333c1dbacd3c35c6912dc59a654)|
|P02|`python choose.py --cloud samples/crossing.json --budget 64`|[d4768c61](https://github.com/juglanshutao-sudo/codex-random/commit/d4768c61a85e9c94831c82a4d7011ecc7152b7a7)|[d2f727a4](https://github.com/juglanshutao-sudo/codex-random/commit/d2f727a469736333c1dbacd3c35c6912dc59a654)|
|P03|`python study.py case --family tone --gap 192 --bridge .01 --sigma 0 --seed 7 --sign=-1 --out run/local`|[b44cd518](https://github.com/juglanshutao-sudo/codex-random/commit/b44cd518f28db221fd06dd3d4a7fbe489c1d3951)|[d2f727a4](https://github.com/juglanshutao-sudo/codex-random/commit/d2f727a469736333c1dbacd3c35c6912dc59a654)|
|P04|`python decisions.py case --archive evidence/v1 --p 16 --n 21 --spectrum spike --rep 0 --a OAS --b CV`|[dc6941be](https://github.com/juglanshutao-sudo/codex-random/commit/dc6941be67e5214c8c8f5b69c61b91ec987548b2)|[3ab06b11](https://github.com/juglanshutao-sudo/codex-random/commit/3ab06b11722716fe46a6aa90b837b2bc7ed1ae8f)|
|P05|`python3 side_index.py check examples/river.json examples/river.csv`|[db9d6dd3](https://github.com/juglanshutao-sudo/codex-random/commit/db9d6dd32cd908f2609938772d2ea28d82e1a3cc)|[548d79ca](https://github.com/juglanshutao-sudo/codex-random/commit/548d79caa52c46a60913220b8a7aebbb8ce7a7c5)|
|P06|`python map_holdout.py examples/boston/annotation.json --origin -71.06 42.36 --neighbor-radius-px 150`|[1d811ae5](https://github.com/juglanshutao-sudo/codex-random/commit/1d811ae5a1fbeec051e834732491ef0e5d22a76f)|[b995c9e1](https://github.com/juglanshutao-sudo/codex-random/commit/b995c9e18b95de1492691118b278f78c7c85bad9)|
|P07|`python replay.py examples/pause.obf examples/log.json examples/600.json examples/850.json --timing edge 25`|[e3f3e11f](https://github.com/juglanshutao-sudo/codex-random/commit/e3f3e11ff874bc0bc9845480a54d0beed0b7f981)|[ccbdcc08](https://github.com/juglanshutao-sudo/codex-random/commit/ccbdcc0888ebe6a10dc771ef9e1307b02502059d)|
|P08|`python edge_year.py examples/border.json`|[5246d52c](https://github.com/juglanshutao-sudo/codex-random/commit/5246d52c93e456b38dc033d219e9d609f6a43af0)|[ccf927d9](https://github.com/juglanshutao-sudo/codex-random/commit/ccf927d9740c9237fbc2248538fbb6f2c80f255a)|
|P09|`python stage.py cut examples/bell-signoff.json`|[9141a7cb](https://github.com/juglanshutao-sudo/codex-random/commit/9141a7cb8351c982f4336011914ad9803db8532a)|[edb89812](https://github.com/juglanshutao-sudo/codex-random/commit/edb898121383ed079d01b8a6f2c536483437b3f9)|
|P10|`python line_window.py examples/hi4pi-fits.json`|[af88ef6b](https://github.com/juglanshutao-sudo/codex-random/commit/af88ef6bc32c7547c803fccf7b8872fcab2b104f)|[ccbdcc08](https://github.com/juglanshutao-sudo/codex-random/commit/ccbdcc0888ebe6a10dc771ef9e1307b02502059d)|
|P11|`python pointer.py verify demo/held-light --parent demo/held-still`|[64c1365e](https://github.com/juglanshutao-sudo/codex-random/commit/64c1365eede06fb275e3510ec45e3969b65da6ec)|[038c6b01](https://github.com/juglanshutao-sudo/codex-random/commit/038c6b01291489987a14e8e0752cde8d990d85a8)|
|P12|`python press.py read demo/ink/plate.svg 4 5`|[ba9eb1a5](https://github.com/juglanshutao-sudo/codex-random/commit/ba9eb1a573cd02c72127e967987ed25a3fcca81e)|[038c6b01](https://github.com/juglanshutao-sudo/codex-random/commit/038c6b01291489987a14e8e0752cde8d990d85a8)|
|P13|`python -m http.server 8013 --bind 127.0.0.1`|[061ed81f](https://github.com/juglanshutao-sudo/codex-random/commit/061ed81f009327898875ef157fba6d01d4265377)|[edb89812](https://github.com/juglanshutao-sudo/codex-random/commit/edb898121383ed079d01b8a6f2c536483437b3f9)|
|P14|`python counters.py reach examples/seven/exchange.json o0.1 32`|[a5098725](https://github.com/juglanshutao-sudo/codex-random/commit/a50987254fea4523f81236ffb585a9f762facc38)|[edb89812](https://github.com/juglanshutao-sudo/codex-random/commit/edb898121383ed079d01b8a6f2c536483437b3f9)|
|P15|`python -m http.server 8015 --bind 127.0.0.1`|[7e56f4c7](https://github.com/juglanshutao-sudo/codex-random/commit/7e56f4c70a5267043093b4889d71b612b90ee5ab)|[038c6b01](https://github.com/juglanshutao-sudo/codex-random/commit/038c6b01291489987a14e8e0752cde8d990d85a8)|
|P16|`python -m http.server 8016 --bind 127.0.0.1`|[915c68c8](https://github.com/juglanshutao-sudo/codex-random/commit/915c68c81067f20da9d2b28c9718dbabb48de779)|[3ab06b11](https://github.com/juglanshutao-sudo/codex-random/commit/3ab06b11722716fe46a6aa90b837b2bc7ed1ae8f)|

## 选题、需求与边界

四项研究分别考察重要性采样的漏报、熵正则运输预算、局部幅谱中相对符号的可辨识性和协方差估计的损失排序。每项都经过研究问题与文献、方法与实现、复现与反例三项独立审查。负责人保留假设、数据生成过程、对照和可重新执行的实验。[研究调研](research.json)

交付前另作了一次独立开箱检查。在临时副本上实际运行全部 13 个命令行项目，退出码均为 0。三个网页在 Chromium 中均返回 HTTP 200 并显示可操作控件。公开案例、素材和依赖的出处请随各项目说明核对。

五项实用工具对应五个可查的工作流程。Latah County 的口述史编目者曾手工换算磁带换面时间；历史地图配准教程要求操作者回查误差向量；单开关扫描研究记录了扫描路径和时长；电影档案编目须区分制造年份与拍摄日期；Green Bank 观测文档将谱线参考系、静止频率和速度约定分别记录。具体工具效果由每项保存的算例和测试验证。现有资料不能推定实际馆藏覆盖率、个人辅助沟通能力或天文数据分析的普遍收益。[需求原文、三个参照及推断](workflows.json)

逐项立项记录包含相邻旧项目与机制差异。选题阶段检查已有简索引和同期登记，撞题时替换了重合方向。初选、备选与最终登记有差异，请以本页的 16 项为准。[正式立项](proposals.json) · [碰撞检查](first-collision-audit.txt) · [技术与创作调研](systems.json) · [设计调研](creative.json) · [游戏参照](heatwork.json)

## 团队与验证环境

按说明书 v4.1 执行 create_batch。批次在独立工作目录、专属分支上按槽位单写者推进，登记顺序 1614–1629。主智能体负责登记、整合和回读。P01 至 P16 各有独立负责人，实际并发最多为主智能体加六名子智能体。专项调研与验收分波执行。探索项目三名审查者为 /root、/root/method_review、/root/reproduction，均未参与研究实现。普通作品由实际操作对应领域的评审者签收。交互作品另有先看截图后看实现的独立观察。逐项报告保留未通过的首轮结果、修正后的实测与承认的边界。

云端 Linux，Python 3.12.14、Node.js 24.22.3、Git 2.56.1；浏览器、出图和数值库的实际版本见对应项目。从 Git 冻结对象重建或使用绑定版本的独立运行记录终审。索引采用仓库提供的生成器，在当时最新 main 上重建并检查。变更只涉及本批目录和派生索引，均为非强制推送。[已完成的十六份共享登记](https://github.com/juglanshutao-sudo/codex-random/tree/1297c02cd4ec1c6fd5ecd972f97f169b5f6a86db/registry/20261202-39ef7443) · [初始共享登记](https://github.com/juglanshutao-sudo/codex-random/tree/016b8da6c6b7eab5d63f35a863185c385328bb1d/registry/20261202-39ef7443) · [批次工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/create/20261202-39ef7443) · [公共索引](../../catalog/README.md)

## 仍有范围限制

纸作与镜鼓已经过毫米制版、屏幕或印样验证，尚未实体裁折或装配。棋筹课卡未进行课堂试教。边码案例采用公开馆藏转录，未触检原片。地图项目的波士顿裁片可实际打开，西贡的 BnF 图像服务在本环境返回 403。扫描试次为合成时间记录，未进行真人设备试验。练唱版本经过声波与乐谱核验，尚未由领唱者实唱评估。各项目的终审与说明注明其他方法、格式及数据范围限制。

[早期阶段记录](checkpoint.md)保留了当时进度，交付状态以本页与项目终审为准。
