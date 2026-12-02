# P12 V3 独立终验

**结论：通过。** 项目 20261202-c7a91-P12，评审任务 /root/review_games。复验提交 5b3a2226a6ad03403df8b2d93c23939aacc9410d，在私有目录按 Git 对象 ID 核对项目的 42 个文件，再通过临时 HTTP 服务操作 Chromium 156.0.8078.79。移动端采用触摸模拟。

## 旧问题复验

再次载入合法的 48 个 W 标题和 28 个 W 样签名。SVG 中标题右缘 255.79 mm，版宽 297 mm；第一张签名右缘 97.31 mm，签框右缘 99.67 mm。对照初审分别为 351.02 mm 和 129.94 mm。在 320px 视口实测 document.scrollWidth 320，初审为 619。另跑长宽字形、混合 Unicode 和短名字的预览与导出 SVG 边界检查；重新打开编辑框仍保留完整原文。实看本次生成的长标题手机截图，工作标题换行，导出按钮可见。

## V3 全版缩印审计

独立载入两个自造母纹，A 全空，B 只有两墨点。关闭旋转与平移后，8、4、2、1 四档的原始距离均为 2/64。下载实际 JSON，每档 units 均为 2、双方位移和旋转均为零。编辑一格即隐藏过期审计。另用 Orbit Proof 重新计算 6 对×4 档，初始粗尺度两档各有一组缩印碰撞，改一格后这两处碰撞消失。数值被改写的报告触发 “Witness disagrees with recorded distance”。重做 V1 独立图案旋转位移、撤销、文件重开、非法输入保留、触控及 A4 SVG 输出均通过。

运行 `python tests/layout.py`、`python tests/audit.py`、`python tests/browser.py`（上述运行写入临时证据目录）、`node --test tests/core.test.cjs tests/model.test.cjs` 及独立 Chromium 驱动。实际查看 evidence/v3-audit-desktop.png、v3-audit-mobile.png 和新运行的手机长标题图。审计汇总分别显示等价对和缩印新增的碰撞数，可转入对应样本检查。可复查 plate.js、app.js、core.js、verify_report.py 和 evidence/v3-audit-check.json。独立会话无页面或控制台错误；验证覆盖矢量版尺寸与屏幕渲染，未做实体输出试印。
