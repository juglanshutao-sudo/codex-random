# V3 · 邻域留出与逐点回查

旧图在密集标记支撑下可能有很小的逐点偏差。这一版为每个标记分别删除指定像素半径内的全部原标记，预测圆心点的位置；对原控制点及训练凸包、不可辨识原因、米制差向量和跨日界线矢量使用相同判据。导出的逐点裁片链接指向源图声明的 IIIF 服务。

## 重跑

从项目或源码快照解压根目录运行。

```sh
python -m unittest -v
python docs/reviews/practical-probe.py
python map_holdout.py examples/boston/annotation.json --origin -71.06 42.36 --neighbor-radius-px 150
python map_holdout.py examples/saigon/annotation.json --origin 106.7 10.78 --neighbor-radius-px 2800
```

[波士顿终端记录](boston.txt) · [西贡终端记录](saigon.txt) · [实测服务响应](iiif-probe.json) · [15 项测试](tests.txt) · [初审探针复验](review-replay.txt)

波士顿点 1 同时留出 1、2、8 后升至 14.544 米。西贡点 3 的 2800 像素圆只有它自己，保持 72.534 米。合成测试让两枚相距恰好 5 像素的控制点共同错移 (30,40) 米。逐点留出时两点的偏差均小于 1 米，同时留出时两点各回到 50 米，半径降到 4.999 后恢复逐点结果。无训练点、少于三点、共线、正好落在半径边缘、裁片越界与无服务均有测试。热区圆可能重叠，核查独立参照底图才能判断实际配准精度。

2026-12-03 的 IIIF 在线实测以 GET 读取两个波士顿 JPEG，检查 301×301，并打开图像；西贡图像请求及 info.json 返回 403。该站的验证范围是从公开标注到 IIIF URL 的构造、参数和本地图幅边界。生成导出文件无需联网。
