# V0 ｜长曝光该保留什么

观众可以用经纬度、季节、朝向与种子亲手做一张模拟针孔相纸，再从逐日记录回看画面为何有空缺。固定机位、可见天数的累积与连续云带是核心。默认面向赤道，朝向可改，局部地形取自虚构风景。本作品不读取真实天气或地貌。

2026-12-01 查阅的三个参照

* NOAA GML 给出年相位、时差与赤纬傅里叶近似，输出真北顺时针方位。采用该低成本近似与局地东、北、天顶向量。几何中心高度控制地平线，因为大气折射和太阳视圆面超出本作品精度。[General Solar Position Calculations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF)
* Justin Quinnell 的布里斯托六个月作品，桥与地形留下相对清晰的轮廓，天空用有空缺的弧线记录晴时。采用连续时间云层和共同参与遮挡及显影的前景轮廓。自己生成风景与底纹。[艺术家作品集](https://justinquinnell.wixsite.com/pinholegallery/solargraphs) · [作者署名的作品与说明](https://science.nasa.gov/image-article/apod-2009-january-15-suspension-bridge-solargraph/)
* ESO 的 La Silla 曝光描述了直接扫描纸面和数码反相的处理，还展示了反射造成的次级光迹。模拟器选择精确的 RGB 数码反相和单一直接太阳光迹。染色、边缘失光与扫描纹理是艺术处理。[Solargraphy at La Silla](https://www.eso.org/public/images/lasilla_solargraph-cc/)

V0 的平地、无云、春分基线用每度五个像素投影，比较 60 / 10 / 1 分钟散点最大间距。重跑 `python research/probe.py` 可和结果 JSON 对照。小时散点会留下数十像素空白，盲目连线则会跨越相机后方与云层。V1 改为 20 秒采样及保能量的双线性沉积。

验收包括春分东西方位、南北极昼夜、视域越过真北、同种子同字节、不同种子改变云隙、逐日合计和线性光迹栅格守恒、实际解码和查看正负片。风险集中在太阳近天顶方位奇点、年界、赤道季节解释和固定调色造成暗部饱和。
