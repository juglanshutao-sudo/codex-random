# 木纹嵌片台 · Veneer Pairs

[V3 独立复验与冻结版本](REVIEW.md)

从鸟羽中的一块羽枝开始，换木皮、转纹理、翻到背面看切侧，再去试片校准面比较锯缝与倾角。输出的底板孔位稿和嵌片套准稿沿用同组分区编号。作品能重开，试片的每次测量也能随作品交接。

从本目录运行 `python -m http.server 3000`，打开 [本机创作台](http://localhost:3000/)。界面与纹理都随项目提供，运行不需要联网或安装 JavaScript 依赖。

![鸟羽拼板和选材面板](evidence/desktop.png)

## 作品和操作

1. 在画板或分区下拉框选一片木皮，选择材种并转动纹向。也可新建空板，点击顶点后闭合，再用毫米坐标精确编辑。支持 136×84 mm 板面内最多 40 个互不相交的简单多边形。
2. 打开「试片校准」，选择叠放次序与齐平面，输入厚度、测缝、倾角。在「轮廓风险」展开具体片号、加工面、相接或融合位置。正负号表示单边间隙或过盈，板面和纸稿的毫米坐标自当前视图左上角起算。
3. 对同批余料做圆形试片，输入（孔径 − 片径）÷ 2。离开实测字段即记入试片册。下一次换角度后可比较实测减预测的残差。相同的重复读数用「再记一次相同读数」。
4. 「保存作品」下载含分区、纹向、校准及历史的 JSON。「等大图稿」可打开打印窗口或下载独立 HTML。图稿含两个加工层、试片、木皮清单，遇到风险或历史记录会另附专页。使用 A4 纸按 100% 打印，先复核 50 mm 标尺。

| 作品 | 可重开文件 | A4 PDF |
|---|---|---|
| 鸟羽，0.60 mm 嵌片 | [作品文件](examples/feather-spaced-060.veneer.json) | [四页图稿](evidence/feather-060-A4.pdf) |
| 鸟羽，1.20 mm 嵌片 | [作品文件](examples/feather-spaced-120.veneer.json) | [四页图稿](evidence/feather-120-A4.pdf) |

旧版 [0.60 mm](examples/feather-060.veneer.json) 和 [1.20 mm](examples/feather-120.veneer.json) 样本维持原坐标，导入后可观察羽轴间距不足的风险。附上[校准画面](evidence/calibration.png)和[小屏画面](evidence/mobile.png)。

## 可复核的模型

在选定齐平面，设两板要相对移动的高度为 d，倾角为 θ，水平切缝为 k。板面测缝直接给 k；若输入锯片法向厚度 b，取 k = b / cos θ。胶面齐平采用下层厚度，饰面齐平采用上层厚度，两者都加垫片厚度。切侧及叠放顺序决定符号，单边预测间隙为 k − s·d·tan θ。法向测量且方向适配时中性角为 arcsin(b/d)。

孔壁在四个实体表面按深度产生独立偏移。同一底板面比较孔与孔，同时检查单片退化和超出板边，报告风险处的坐标。这里假定稳定切缝、平行板和直线段斜接，尚无同材实切证据。纹理为原创的程序示意，不同批次木皮的纹色另需现场选择。

## 复现与来源

- `node tests/spike.cjs` 检查解析圆样、零角度、反向轮廓、切侧和窄腰退化。`node tests/review-fit.cjs` 检查相邻孔的融合、相接与分离、板边及深层案例。
- `python tests/journey.py --evidence /tmp/veneer-journey` 检查桌面及手机的选材、编辑、镜像、保存重开、坏文件保护、两套打印页数及标尺。浏览器测试使用 Python Playwright、Chromium 及 PyMuPDF。
- [设计依据与三个参照](docs/design.md) · [V0 预先判据](docs/V0.md) · [V0–V3 改动及剩余限制](docs/iterations.md) · [原创纹理生成器](textures/generate.py)。

用 `python -B tests/second-journey.py --evidence /tmp/veneer-trials` 重现审查反例、旧版有读数文件迁移、两次模拟试片、跨设备重开及风险标点打印。可直接打开[两次模拟读数的作品文件](evidence/V3/two-simulated-trials.veneer.json)、[带历史页的五页图稿](evidence/V3/coupon-history.pdf)、[双矩形风险标记图稿](evidence/V3/risk-proof.pdf)和[数值回执](evidence/V3/results.json)。[桌面试次记录](evidence/V3/desktop-history.png) · [360 px 试次详情](evidence/V3/mobile-history.png) · [桌面风险现场](evidence/V3/desktop-risks.png)
