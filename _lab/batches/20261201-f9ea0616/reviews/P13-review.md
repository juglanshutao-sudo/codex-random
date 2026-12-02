# P13 夜谱刻版 · 独立审查
审查人 /root/p14。作品负责人 /root/p13。审查人仅测试、提出问题和核对结果，没有编辑作品。审查目标为在电脑和手机构图、细查、再印一张可复原的虚构星图。

## 先看截图
先打开 V1 的 `evidence/v1-desktop.png` 和 `evidence/v1-mobile.png`。当时只收到目标与这两张图。桌面宽幅图给足版面，控制与成品名称可辨；手机整张缩印后，星名变小，必须经由右下细查入口。该入口对比小，Print notes 后有空方块，所选 Tide 的大块青色与深蓝底墨关系不清。建议操作区有可见边界，使用不依赖字库的图标，让墨样反映成图。

作者修改后重新打开 `evidence/v2-mobile.png` 与 `evidence/v2-mobile-detail.png`。右下检视按钮有边框和放大镜，Print notes 箭头正常，所选与未选墨样可辨。实际测试 390 像素视口，4 倍局部检视区宽 337、内容宽 1346，水平垂直均可移动到 250 像素，星名与折线可读。问题关闭。

## 独立操作与交付
以临时 localhost 静态服务器从项目根目录启动，使用 Python Playwright 驱动 Chromium（390×844、触摸模式），经真实输入框和下载按钮完成。没有采用作者的样张或默认种子。
- 种子 `河岸 & 𐀀`、Split、密度 100、七星群、Ember。导出 JSON 的六项配方与输入完全一致。ElementTree 独立读取 SVG 的 600mm × 400mm、viewBox 和可解析的配方元数据。SVG 243,525 字节，SHA-256 为 `3f8566d3fa8e0216848c097427aec32c92c8ffafe0a329e248c8639a31dd1bef`。
- 换种后上传错误版本文件，出现错误提示；导入原配方、导出的 SVG，以及刷新后的再次导出，均与首份 SVG 字节一致。空白种子使导出失效。整个浏览器流程没有 pageerror。
- V3 在手机上从列表定位第七星群，显示 Reed、D3、6 颗连接星并自动设为 4 倍。设为零星群后检视器的定位菜单禁用。
- 阅读 `engine.js` 的逐格邻域最小距离、参数与种子验证，`plate.js` 的向量刻版/文本转义，以及 `studio.js` 的导入解析和按元数据重建。重跑 `node test/geometry.js` 的 180 份满密图，多种布局最小间距均高于 5.4000，10 个非法输入被拒。核对了 README 的启动、操作与物理打印限制，以及项目号和浏览器入口。

绑定 V3 产品文件 SHA-256（已实际读取）：
```
7a578abde53bbc46c81c7a090f886450f3534cd7a90ff108e6057e4fb894afbb  engine.js
69022df3b3fbec9cfa9356c6f13d116c553f580efb41c637802ac0d4f446243a  plate.js
8f2dc024fc8e81706a43139dab70f837e8b55403b9edc61d6ea6c81e9babd913  studio.js
6c218a0efb930e7caa80d1ed70a96e91f1797b9baba47f23f604bf54d736e2d2  studio.css
74b709e06af8b5e2dadabddd71a4455cda0bd68d1e00d6e9f514467031d061c0  index.html
```
研发验收通过。独立验证覆盖屏幕呈现、矢量文件解码及同版再印；没有操作实体印刷机，也没有验证远端发布。
