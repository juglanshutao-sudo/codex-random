# P09 静水泊地 · 独立产品与盲视觉审查

**复验通过，末关码头提示已修正。** 独立任务 `/root/review_visual/P09-product`，初审提交 `12b46fc448e30b37e9b42122dde7419ec4350637`，复验提交 `5f4fe1b19bac96352ec22cc851da1b9ffebfe72b`。测试均在私有副本 `/tmp/visual-7f42/stillwater-moorings--7f42--p09` 完成。Linux x86_64、Node 24.22.3、Python 3.12.14、Playwright 1.62.0、Chromium 156.0.8078.79。

## 先看图，再看源码

只看原版桌面图和手机图时，海图上的船、流向、信封和旗帜可以区分，图下注明第一桨向东；寄件清单把 E3 的信和 G3 的终点对应到了地图。潮相条同时写出当前潮和下一潮。桌面右手即是操作区。390px 手机上坐标数字较小，下部方向盘与海图相隔较远；直接点击邻格能少滚动。这些观察在打开引擎、说明和测试前已记录。

## 独立操作及复核

- 阅读 `engine.js`、`app.js`、`levels.js` 和海图绘制逻辑。另以 Python 按说明实现邻接移动、限一次漂移、潮相反转及邮件集合，独立 BFS 未调用游戏的 step 或 search。以解出的方向键路线在 320×700 Chromium 中完成了六图。各图最短路依次为 `EEEEE`、`WWWWNNNNE`、`HWWWWWN`、`NEENNNWWWWWWSSE`、`NENWNHSEEEESSSNN`、`SNEEENEENNSSWWNNWWW`，实际桨数与最佳成绩及标杆 5、9、7、15、16、19 相同。禁用候潮后第 3、5 图不可达。
- 首图先注入损坏的本地 JSON 存档再刷新，正确回到初始海图。重新开始后，东划至 C3，在非系泊点候潮被拒，仍计 1 桨；Z 撤回到 A3，刷新后保留 5 桨最佳。六图均打开全文航海日志、确认末条可见，最终海图登记册为 6/6。320px 页面实测宽 320px，独立浏览器脚本无页面异常。
- `node tools/verify.cjs > /tmp/visual-7f42/routes.json` 与 `diff -q evidence/routes.json /tmp/visual-7f42/routes.json` 返回 0。`python tools/browser.py --chromium /usr/bin/chromium --output /tmp/visual-7f42/game-screens` 在 1340×900 复演全部关卡、逐桨滑块及起始潮相，在 390×844 触控复现点 B3 后抵达 C3、通关及候潮后刷新。该游戏输出保存在浏览器的进度与复盘记录，没有下载功能。
- 独立样本可在测试副本执行 `node -e "console.log(JSON.stringify(require('./levels.js')))" > /tmp/visual-7f42/levels.json`，再运行 `python /tmp/visual-7f42/independent.py`。手动复现首图五次向右即可核对 1、3、5 桨的漂移、交信和抵港。一次性移动边权在全状态上相同，符合等代价 BFS 的适用条件；在当前位置重新给出提示、允许撤销，也能对照参考游戏的 Solve/Undo 说明。[Red Blob 路径搜索教程](https://www.redblobgames.com/pathfinding/a-star/introduction.html) · [Inertia 操作手册](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/inertia.html)

## 发现和边界

- **初审低严重度，已关闭。** Last Light 的文字说北码头仅在最后一次投递后开放。该图从起点按 `EEENNNWWW` 可先抵达 B1，邮件掩码 4，即仅完成三封中的一封。游戏正确地允许继续航行，胜利仍要求送齐。把该句改成 “Finish at the north berth after the final delivery.” 可让提示与规则一致。
- 有较强视力需求的玩家可能需要放大手机海图的行列编号。本次测试覆盖 Chromium 模拟触控、真实页面、键盘输入与存档；实体手机及真人屏幕阅读器体验仍待验证。


## 修订版复验

从修订提交另建私有副本。运行 `python /tmp/visual-7f42/p09corrected/recheck.py`，在新会话由 Charts 打开 Last Light，可见提示已改为 “Finish at the north berth after the final delivery.”。实际输入 `EEENNNWWW` 后，UI 显示 B1、第 9 桨，仅 Harbormaster 勾选，胜利入口未出现；向东离开至 C1 后可继续送件。随后重跑 `node tools/verify.cjs`，输出仍与发布路线逐字节相同。重跑 `python tools/browser.py --chromium /usr/bin/chromium --output /tmp/visual-7f42/p09corrected/ui`，桌面完成 6 关，手机完成 1 关，复盘与重开存档均通过，页面异常 0。独立复验签署任务 `/root/review_visual/P09-product`。
