# V4-N46-2EAD8E-P13-R1 · 旧标签返回原谱

Chromium 156.0.8078.79，Python Playwright，同一浏览器上下文的 A、B、C 三页访问同一个本机 HTTP 源。所有改针与导航均由点击页面控件触发。测试只读共享存储用于比对。每次红绿测试使用新上下文，独立分配本机端口。

| 检查点 | 旧版 | 修复版 |
|---|---:|---:|
| A 完成示范，回放、前进两针、改针，随后 B 打开 | 2 条 | 2 条 |
| A 再回放、前进两针、改针 | 3 条 | 3 条 |
| B 只点「返回原谱」 | 2 条 | 3 条 |
| C 新开 → 刷新 | 2 → 2 | 3 → 3 |
| C 刷新后能选到的最后一条 | 变体 1 | 变体 2 |

旧版基线 `4a833156dad32111ff400790cc4431bcf71eb575`，app.js Git blob `e8b776ef26798bf35c9200c5757009dfdec6dac9`。旧处理器切换活动谱时，将 B 内存中的两条线路整册写回。脚本在此版本退出 1，11 个断言中 6 个失败。[原始记录](red/trace.json) · [C 刷新后选择最后一条](red/C-last-available.png)

修复版 app.js Git blob `4480d16a75551b101ddfb45dde0af1f19c9bd642`。切换时先读取最新谱册，单独保存选谱位置及对应的内容版本。B 的导航对共享内容键的字节没有影响。C 能读回三条线路，父索引依次为空、0、1。实际下载 JSON，在全新浏览器上下文导入并刷新，三条线路的针序、来源和活动谱均与导出一致。替换导入另一册后，刷新恢复该文件指定的活动谱。11 个断言全过，退出 0。[原始记录](green/trace.json) · [C 刷新后选择最后一条](green/C-last-available.png)

在项目目录运行以下命令。对旧版复验时，将本次的 tests/shared_tabs.py 放入基线的 tests 目录。传入 --output 可保存实际的状态轨迹和运行截图。

```sh
python tests/shared_tabs.py --output /tmp/arc-r1
```

另在修复源码的独立副本中运行下列现有测试。两种改针续局分别为 2∶2、2∶1，刷新后可继续操作。成功重开真实导出的文件，带循环父节点的导入被拒，原谱保留。桌面与 390×844 触屏流程均通过，三个浏览器脚本的 pageErrors 均为空。

```sh
node tests/engine.cjs
node tests/book.cjs
python tests/browser.py
python tests/variations.py
python tests/comparison.py
```

此工单验证旧标签切换活动谱期间的分支保留。两个标签同时落针或同时导入不在本次并发验收范围。
