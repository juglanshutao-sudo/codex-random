# 木纹嵌片台 · Veneer Pairs

从一片鸟羽的分区图开始，选一块嵌片，更换木皮、调整纹向，在镜像视图中核对拼接。切换校准工作面，输入木皮与垫片厚度、锯缝定义和倾角，查看模型预测的单边间隙。胶面或饰面作为齐平面的选择会改变有效厚度。保存作品 JSON 后可以重开、调整并打印配对 A4 图样。

从本目录运行 `python -m http.server 3000`，浏览器打开 http://localhost:3000/ 。载入 [0.60 mm 作品](examples/feather-060.veneer.json) 或 [1.20 mm 变体](examples/feather-120.veneer.json)，选择嵌片后查看纹向；在输出界面用实际大小打印。核对纸上的尺度标记，并在同材试片上测量后再定加工参数。预测采用恒定锯缝、平行表面和稳定倾角，尚无实体试切证据。

![编辑鸟羽嵌片的运行画面](evidence/desktop.png)

[可打开的 A4 图样](evidence/feather-060-A4.pdf) · [校准画面](evidence/calibration.png) · [小屏画面](evidence/mobile.png)

`node tests/spike.cjs` 核对圆形间隙、角度符号、反向轮廓与窄腰部退化。`python tests/journey.py --evidence /tmp/veneer-journey` 用 Playwright、Chromium 和 PyMuPDF 在浏览器中完成选材、保存重开、镜像、轮廓编辑及打印输出。木纹由 [生成脚本](textures/generate.py) 产生。四种界面方向、三份工艺参照与需求依据见[设计与来源](docs/design.md)。[核心假设与 V0](docs/V0.md)。
