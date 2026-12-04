# P09 跨标签存档复验 · V4-N46-1369B9AA2B-P09-R1

基线提交 `4a833156dad32111ff400790cc4431bcf71eb575`，app.js Git blob `fdc054fad5db8761be463bf401da73f189934915`。修复与测试提交 `0158cbd26b9795d7126f678bbe6c47a34a79089c`，app.js Git blob `c85bef4da4690c6f7610eb772f070326f59319f9`。两版均从同源本地 HTTP 实际运行于 Chromium 156.0.8078.79。每个用例的标签共用一个全新的浏览器上下文。

| 实际操作 | 基线 | 修复后 |
|---|---|---|
| A、B 从空白存档打开，A 在青芦湾举高杆并推进一拍 | 青芦湾日志为 `[1]` | 相同 |
| 旧 B 只在地图点红砖水塔 | 青芦湾日志变为 `[]` | 仍为 `[1]` |
| C 新开，返回青芦湾，刷新 | 第 1/5 拍，余旗 3 面 | 第 2/5 拍，余旗 2 面 |
| 另开一组标签，先完成外港九只归巢，再让旧 B 切关 | 外港七拍与最高分 9 均丢失 | 七拍路线、最高分 9 均保留 |

[红测输出，退出 1](chromium-red.txt) · [绿测输出，退出 0](chromium-green.txt) · [C 刷新后的基线截图](c-red.png) · [C 刷新后的修复截图](c-green.png)

原地图处理器用标签打开时读到的全部数据覆盖共享存档。修复沿用 `murmuration.play.v1`。导航从最新存档只改所选关卡；推进、撤回和显式重飞只改操作所在关的航程，完成该关时取最高分。预览、复盘和导出保持只读。支持 Web Locks 的浏览器串行执行同源读改写，写入后再显示确认拍数。在缺少该 API 的环境中使用同步读改写，本次并发保证验证于上述 Chromium 的 localhost 环境。

竞争用例中，第三个标签暂时占用写锁，另外两页分别点击青芦湾与红砖水塔的「飞一拍」。释放后分别保留 `[1,2]` 和 `[3]`；第三关的路线与最高分 9 保留。随后在不同页面撤回、显式重飞，并核对最后选择的关卡仍为红砖水塔。

## 完整单关对照

独立测试者先在指定基线的 Git 归档上跑完整流程，随后同一脚本对候选复跑。先建立红砖水塔满分路线和外港一拍，再回青芦湾走完 `[0,3,0,0,0]`，8 只归巢，目标 6 只。切换到对照路线时导出的仍是实际五拍。从结局撤回后显示第 5/5 拍，显式重飞并刷新后显示第 1/5 拍。青芦湾与水塔的最高分均保留为 8，外港未完路线也保留。两版独立记录逐字节相同，SHA-256 为 `ba5b2588be64568187110eb1c6625a752115c8c81c09faaef0670f633b8f7ee2`。[基线记录](control-baseline.json) · [候选记录](control-candidate.json)

原有三关桌面与 360 像素窄屏回归均通过。异步保存时用界面显示的目标拍数作为确认点，随后读取分数、余旗并立即刷新核对。原有分数、导出、胜负及撤回断言均保留。[浏览器套件输出](browser-suite.txt)

## 复验命令

在本 PR 的 P09 目录运行。浏览器测试需要 Python、Playwright 和 Chromium，可用 `CHROMIUM` 指定浏览器路径。第一条浏览器回归在指定基线预期以状态 1 退出。

```sh
base_dir=$(mktemp -d)
git archive 4a833156dad32111ff400790cc4431bcf71eb575:murmuration-desk--1369b9aa2b--p09 | tar -x -C "$base_dir"
python -B tests/tab_navigation.py --root "$base_dir"
python -B tests/tab_navigation.py

python -B tests/single_stage_save.py --root "$base_dir" > "$base_dir/control-before.json"
python -B tests/single_stage_save.py > "$base_dir/control-after.json"
cmp "$base_dir/control-before.json" "$base_dir/control-after.json"

EVIDENCE_PREFIX="$base_dir/current" python -B tests/browser.py
node tests/routes.cjs
node tests/survey.cjs
node tests/debrief.cjs
```
