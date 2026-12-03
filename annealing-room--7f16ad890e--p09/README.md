# 余温窑室

面向喜欢推演和改进解法的玩家。在一条窑架上的三个热玻璃工位之间插入隔板，以免玻璃在冷却时开裂。相邻热交换、单拍耗材和全程可见的风口表共同决定要保护哪一件、何时放行余温。这个题材能把“保护当前这拍”与“为最后一拍留板”的取舍放在同一排工位上。

**直接试玩**　打开 [index.html](index.html)。若浏览器限制本地文件，可在项目目录执行以下命令，然后打开 http://127.0.0.1:3709/ 。

```sh
python -m http.server 3709 --bind 127.0.0.1
```

1. 首窑“热芯初试”有四拍和两块隔板。点选“隔开 B 与 C”，可以看到 B 的预计应力从破裂范围降到刚好触及上限。选项都会立即更新数值，点“推进”才真正消耗这一拍。
2. 失败示范：首拍选择“保持直通”并推进，B 的应力为 6，上限为 4。点“撤回一拍”可以从该处改排，“重新入窑”则从头开始。
3. 一条首窑成功路线依次为隔开 B 与 C、直通、直通、隔开 A 与 B。最后热量均达标后可逐拍回放或进入下一窑。六张工单保存各自的操作记录，点工单册可切换。浏览器的 Tab、Enter、空格及触屏均可操作。

4. 想挑战用料，可以从工单册打开第三窑。首次合格后出现“节料纪录”，列出个人最佳和最少用板数；重新入窑可以尝试省下一块。回看最佳路线可跳到任意一拍，若当前试排该拍不同，回放同时列出两种选择。

![窑架和调度隔板的桌面实机画面](evidence/v2-desktop.png)

## 规则与边界

每拍从同一组初温计算两个开放接缝的热流，较热一方向较冷一方转移温差四分之一，舍去余数。一块隔板可让一个接缝的当拍热流为零。然后全窑各散热 1，风口工位额外损失时序表中的数值，热量下限为零。每件玻璃的新应力为旧应力加上该拍热量变化的绝对值，再减本件缓冲值，最低为零。应力恰好等于上限仍安全，越过上限立即破裂。只在最后一拍检查出窑温限。

六张固定工单覆盖 4 至 8 拍。有些工单存在多个有效解，最终工单只有一解。读数均为离散游戏单位，只适合解谜。工单和最佳路线按同一浏览器来源存入 IndexedDB，标签页的当前工单和预选隔板由 sessionStorage 记录。首次开启会导入先前 localStorage 中可重放的工单。若无法打开数据库，本标签页可以继续游玩，关闭后进度会丢失。同单在另一页有更新时，陈旧的推进、撤回或重开会被阻止，界面载入最新工序。不同工单可以分别排程。

每张工单保留首条用板最少的个人获胜路线。取得更低用量才会替换；撤回和重开只影响当前试排。“理论最少”由游戏规则枚举合法分支得出，成功后展示。旧档若仅存通关标记，玩家再次完成该单后即可建立节料回放。

## 可复查证据

```sh
node tools/select.cjs | diff - evidence/selected.json
node tools/certify.cjs | diff - evidence/v0-certificate.json
python tools/browser_check.py
python tools/tabs_check.py
python tools/record_check.py
node tools/minimum.cjs
```

浏览器检查需要 Python Playwright 和 Chromium（默认 /usr/bin/chromium，可用 CHROMIUM_PATH 覆盖）。browser_check.py 自启 3709 端口，其余双标签和节料测试各自使用临时本机端口。六关和两种失败通过真实点击走完。首单验证 390 和 320 像素布局，另行复验双标签、V1 存档升级、最佳路线升级、并列及重置后不丢纪录。V3 运行输出见 [全程](evidence/v3-browser.txt)、[双标签](evidence/v3-tabs.txt)、[节料回放](evidence/v3-record.txt)、[最小用量交叉核验](evidence/v3-minimum.txt)。

阶段记录见 [V0 机制](evidence/V0.md)、[V1 完整流程](evidence/V1.md)、[V2 评审修正](evidence/V2.md)、[V3 节料重玩](evidence/V3.md) 与 [设计方向](evidence/design.md)。[手机达到上限](evidence/v2-limit.png) · [手机超过上限](evidence/v2-over.png) · [个人最佳回放](evidence/v3-replay.png)

## 三项参照

2026-12-02 查阅下列开发者说明或手册，比较其可交互能力。

| 参照 | 对此作的具体启发 | 目前的差距 |
|---|---|---|
| [Into the Breach，开发者商店说明](https://store.steampowered.com/app/590380/Into_the_Breach/) | 公开敌人下一步行动让玩家有条件反制。本作公开风口全程，并在提交前计算玻璃的下一拍。 | 窑架只有两个接缝，不具备地图地形和多单位调度的组合空间。 |
| [Opus Magnum，Zachtronics](https://www.zachtronics.com/opus-magnum/) | 同目标下可用更少构件或更少周期。有限板材与多解工单保留对用料的选择。 | 已支持最佳节料路线与理论最低用量比较。六关仍使用固定窑架，没有开放式机械布局或玩家工单编辑器。 |
| [Net，Simon Tatham 手册第 3 章](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/net.html) | 连通状态高亮、键鼠并行，以及可选的唯一解生成。窑架以高亮接缝跟随选择，另以枚举证书核实每关解数。 | 只提供固定选关，无尺寸和种子参数供玩家组合。 |

## 依赖与许可

浏览器运行入口只有本地 HTML、CSS、JavaScript 和三张原创透明 PNG，无网络字体、分析服务、包管理器或运行库。字形由浏览器使用本机字体。原创源码与玻璃模型、渲染图按本目录 [MIT 许可证](LICENSE) 提供。离线制图脚本 [cast.py](tools/cast.py) 通过参数化网格和折射材质生成三个标本，可执行 `blender -b -t 3 -P tools/cast.py` 重制。构建素材使用 Blender 4.3.2（GPL），验收使用 Node.js（MIT）、Python（PSF）、Playwright（Apache-2.0）和 Chromium（BSD 与组件许可），均未随作品分发。2026-12-02 实际阅读 Codex Designer 指定原生分支的方法、工具表、日光编辑示例，采用四方向取舍和真实截图检验。
