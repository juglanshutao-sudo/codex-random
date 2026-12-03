# 独立产品审查

## 先看成品

只看数字键盘单页与 Apple 模板第 2 页。数字键盘共有 17 个 14 mm 方孔，十字和逐键编号明确，长键中心位于同行或同列相邻格的中间。第二张图以红色描出 K075 和 K077 的相交孔线，右下有红色“2 flagged switches”。左侧和右侧有配准十字，页头 2,1 / 2 × 1、下方 50 mm 线和 10 mm 重叠说明提供拼版方向。第二页左边的孔与编号有裁断，需与第一页合并后才能完整识别。看图不能验证印刷尺寸或重叠区两页是否真正同坐标。

## 第一轮实操 · c3233fda

本目录相对 c3233fda 的 git diff 为空。读 plate.py、geometry.py、sheets.py。SwillKB 的官方文档描述从 KLE 到板壳 CAD 的完整流程；本作实测范围为矩形轴孔纸样、CSV 和几何诊断。[SwillKB 工具说明](https://builder-docs.swillkb.com/)

- 实跑 python -B verify.py 和 python -B check_upstream.py /tmp/p12-apple.json /tmp/p12-serial.js。后者自行核验原 KLE 两文件 SHA 并执行原编辑器逻辑。数字区 17 键无冲突，公开 Apple 输入 78 键两页一对重叠，最大中心误差 0.000000500 mm，自绘旋转组 6 键最大 0.000000584 mm。90° 旋转、非正方孔、无效输入、重印稳定通过。
- 另用 CLI 实际生成 Apple 版，退出 1。对两页 PDF 读取矢量路径，K075/K077 所在的第二页绘图区有 12 条红色线（8 条边和 4 条中心线），第一页为零。两页底部都标着「2 flagged switches」，书面理解为整份总数；可选改进是注明 layout total 或逐页列号。
- 输出失败反例：将 demo 复制到临时目录，将其中 coordinates.csv 替换为同名目录，再以 examples/cluster.json 导出到该位置。在本次文件系统上退出 2，但 proof.pdf、plate.svg 与 report.json 已经换成了新布局。把障碍改为 proof.pdf，退出 2 后 SVG 和报告同样被换走。plate.py 逐件 os.replace，没有在后续失败时恢复前件。请用同一临时反例复验所有原有常规文件前后哈希不变，同时成功重跑须得到完整一致的一套。基线正常开孔与拼版成立，失败更新的成套一致性待修。数字量尺不替代实体打印校准。
