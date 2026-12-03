# V3 · 可达闭合位置的俯视装配诊断

针对双折边实体模板难显示中途干涉，以及 V1 独立审查提出的装配视图缺口，给每跨绘制按尺寸计算的左右折向、胶耳、闭合间隙，并显示整书同步收合的最早接触点。通过正常 edit --opening / render 入口可设置任意开度，保存在导出 scene.json；输入范围外返回 2。保持已冻结 V1/V2 记录。

以 python stage.py render 分别导出 examples/harbour.json 和 examples/fold-limit.json。measurements.txt 从新导出 JSON 读取实际折尖，并用每半跨的欧氏长度独立复算原跨度。正常半合深度 36 mm，最窄间距约 107.215 mm；窄书半合请求被限于首触，板距约 58.095 mm，折尖 x=7.5 mm。六组 python verify.py 通过，包含 0/0.25/1 开度的 CLI 存取、越界拒绝和对导出 SVG 中两枚折尖及红圈坐标的验证。

用 Inkscape 打开正常与碰撞例的 fold-study.svg，以 820 px 宽、白色底导出 harbour.png 和 limited.png。实际查看两张图。港湾四行按层编号，半合左右蓝点分开，压平时板线重合。窄书两列均停在同一接触点，红圈对准两蓝线的交点。未打印、压折或测定实际材料。独立复验归评审者。
