# 无撞击卡农

用同一个打击动机排出一整圈没有空拍、没有合击的声部。打开《榉木接力》后先播放，单独静音第一声部，再把第二声部的入场点从 3 移至 4。拍位证书立即标出两个空格与两个合击格，保留改编即可导出带声像的立体声 WAV。

三个原创建模打击乐小品分别是 [榉木接力](examples/beech/mix.wav)、[釉上落雨](examples/glaze/mix.wav)、[夜班铜声](examples/brass/mix.wav)。各目录同时提供可重开的工程、SVG 谱、逐拍覆盖证书和对应 WAV 的采样事件表。在求解区键入动机可比较固定 0 入场的解与旋转等价类；12 格动机 0,1,4 为无解对照。

每个格位比较的是起音，允许自然衰减尾音重叠。合成录音为 24 kHz 双声道 PCM，循环放音需用户直接操作。求解器面向 2–24 格小周期，作品并未要求两集合同时无周期。
 
离线渲染示例：`node render.cjs preset:0 /tmp/interlock-beech`。也可以传入项目 JSON 代替预置编号。

## 启动与核验

在本目录执行 `python3 -m http.server 8000`，浏览器访问 <http://localhost:8000/>。无需安装前端包。

模型核验用 Node.js 18+，执行 `node tests/verify.cjs`。浏览器核验需 Python 3、Playwright Python 和系统 Chromium，执行 `python tests/browser.py`。[实测截图](evidence/desktop.png) · [演示文件](examples/beech/mix.wav) · [研发阶段](ITERATIONS.md)。

## 参考与来源

- OpenMusic 的 canons 模块把主体击点间隔与各声部入场间隔分开，输出多轨或乐谱对象并允许改变脉冲时长。采用两组独立的节奏数据，另外输出演奏谱和录音。[OpenMusic 文档](https://openmusic-project.github.io/openmusic/doc/Tutorials/canons)
- Fripertinger 的分类页给出了循环群上的平移、覆盖和等价类，附逐行击点表及可查询目录。验收检验每一拍恰好出现一个和；平移归一与周期性须明确。[数学定义与结果目录](https://www.mathe2.uni-bayreuth.de/frib/canons/canon.html)
- Auricchio 等人的 SAT 编码研究列举指定动机的非周期补集，并给出经验证的实验规模。本作借其「固定动机求补集」问题，以小周期完整搜索支持人工改编与反例。普通节奏平铺与双方均无周期的 Vuza 卡农须区分。[研究摘要及论文](https://boa.unimib.it/handle/10281/402261)



程序、图形、示例及合成素材为本批原创，随附 [MIT 许可](LICENSE)。参考链接为原作者的资料。

## 修复正在演出的入场谱

要保留已经排练过的声部，手动改动某一路后，在“保住现有声部”内指定要固定的入场，点“查找最少移动方案”。搜索包括旋转后的精确覆盖，同一声部回到同一格不算移动。先看到逐声部改动，再决定是否采用；音色、静音和圈数随原声部保留。若动机无解或当前声部数不合，界面保留手动总谱。[修复操作画面](evidence/v3/desktop-repair.png)。

## 本次交付的复验依据

12 拍总谱可切换到 0 个可听拍而播放仍继续；固定声部的独立 11,880 种组合证实最少移动两声部。 受验版本 `dafca8f95800`。[visual 复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P14/visual/V3.md) · [批次复现入口](../_lab/batches/20261202-7ab3684e07cb/README.md)
