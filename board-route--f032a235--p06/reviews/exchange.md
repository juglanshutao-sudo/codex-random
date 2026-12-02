# P06 独立功能初审

2026-12-02 02:07 UTC，评审任务 /root/exchange_finish，未参与开发。检查 91f82734311489a4b789759ee268c8ec5eec02ee 的 board-route--f032a235--p06。Linux 6.18.64，Python 3.12.14，Chromium 156.0.8078.79。用 git archive 该提交与目录，解包到 /tmp/xr2/board-route--f032a235--p06。另读同目录 exchange_visual.md 的既有盲审。

从 CLI 重建 daybook 和 upstream/links，两者分别输出「4 张可达板 / 5 张源板 · 17 个可见键 · 7 条诊断」「3 张可达板 / 3 张源板 · 6 个可见键 · 0 条诊断」。find 水返回 2 次/3 次按键到水，find green 返回 p1 (2,2) colors → p3 (2,1) green。用 pdftotext -layout 对照第二页，水位于第二行第二列。自行执行 python checks/verify.py /tmp/xr2/check6 得到「7 boards, 34 slots, PDF pagination, images, keyboard, empty search, 390px layout OK」。首次因主机限制 Chromium socket 无法启动，复跑成功。build 可离线生成，未做实物打印或真人测试。

1. **断链在查词阶段表现为可用路径。** board_route.py:173–176/228/244。命令 python board_route.py find /tmp/xr2/book6/index.tsv 公园 输出「p1 (1,2) 活动 → p3 (2,1) 公园」「1 条路径」，但 audit.tsv 的 play 第2行第1列为 missing_link，页面到达后才标记目标页缺失。纸册辅导者无法从检索结果提前辨别「能定位这个坏键」和「可按它翻页」。建议索引携带键类型/目标状态，CLI 与屏幕搜索同步标出断链，保留实体格。复验同一输入，两个检索入口均显示坏链提示，水的两条正常路径仍可用。路径坐标解释应在搜索结果旁可见，用非对角词 green 与纸本对照。
2. **损坏图片被当成有效图片。** board_route.py:42–60/138–141。独立 1×2 OBF，键 Doctor 的 GIF 数据仅含六字节 GIF89a，build 输出「2 个可见键 · 0 条诊断」，audit.tsv 仅表头，写出 src；Pillow 解码为 UnidentifiedImageError。受影响的沟通符号失效后打印前得不到警示。建议至少校验基本容器结构，提供含板/行/列的诊断与文字回退；复验截断 GIF、可解码 GIF、无图片的文字键三者。
3. **合法标签偶然触发模板二次替换。** board_route.py:229 对整个已插入内容串行 replace。将第二键文本设为字面量 @@OPTIONS@@，index.tsv 保留原文，但产出的 strong 中为 option 元素，其文本为「01　Clinic」。建议一次性只替换原模板占位符，复验两个模板样式文字均逐字保留在索引、页面与纸样。
