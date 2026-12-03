# P12 冻结版独立终验

评审者 /root/design。冻结提交 24cf5d3a40adf969ce6f2781db6c7f9f7c383c95；将该树下 33 个文件逐个按 Git blob SHA-1 核对后复制至 /tmp/d79-designer-final/paper-eclipse--d79ca99cb0--p12。Linux、Python 3.12.14、Node 24.22.3、Chromium 156、Playwright 1.62，实际调用 Inkscape、Poppler 生成和栅格化 PDF。

**原反例已关闭。** 再次从初评文件 /tmp/d79-designer-edition/own.json 导入 Signal blade（五个位置颜色有区别的不对称三角形，另有空白末帧）；另从新建编辑至同样结果，脚本确认旧稿的完整 JSON 等于重制稿。初评空白 GIF 在顶部有槽和圆弧，786 像素偏离背景超过 26/255；本版同一帧的误差为 0/255。我实际打开了重新生成的空白帧。六帧全部与对应作者原稿最近，五个非对称帧的误差均小于各自的反向图；纸盘槽按 60° 递增，取样逆转 60°，PDF 一张 A4，GIF 240×240、750 ms 循环。刷新、另起空白再重开、帧率 19 被拒、原稿保留、两份 SVG 下载均已执行。

**新增套描通过。** 在同一独立项目开启两侧，第一帧正确指向空白末帧与第二帧，轮廓数量分别为 0、1；从第一帧倒退到末帧，两侧均可见一个轮廓，再往前切回第一、第二帧。浓度 85% 正确应用。打开套描后的镜中 SVG 与打开前完全逐字节相同，重存原稿一致。390×844 狭屏可直接在画板旁换帧，没有水平溢出。独立输出 independent-onion-mobile.png 已打开，另外查看冻结版桌面和手机 V3 图，青实线、紫虚线可对应按钮。

复跑命令为 python /tmp/d79-designer-final-p12.py，以及在冻结目录中运行 python tests/clearance.py。后者对 6 至 16 格逐格真实浏览器检查并从 PDF 输出 GIF，十一种格数空白最大误差均为零，四角贴边样本的最大 MAE 为 1.039/255。程序产物位于 /tmp/d79-designer-final-edition/，日志为 /tmp/d79-designer-p12-final-log.txt、/tmp/d79-designer-clearance-final.txt。未打印裁切、装轴或实测光线与实际镜面。本轮未发现新的阻断缺陷。
