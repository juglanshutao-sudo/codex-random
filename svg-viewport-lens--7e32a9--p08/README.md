# 视口校样 · SVG Viewport Lens

给维护跨容器 SVG 的前端和设计人员。打开 SVG，指定输出画幅，再检查每个画幅及嵌套视口的留白、裁切和坐标变换。JSON 将规则计算与浏览器实测矩阵同时保存，便于复查。

![三个视口下的桌面校样](evidence/desktop.png)

## 运行与操作

在本目录执行 `python3 -m http.server 4178 --bind 127.0.0.1`，访问 `http://127.0.0.1:4178/`。支持 Chromium，不需要外部接口或联网资产。

1. 先看自带山景样图，根和山窗分别有一个 viewBox。
2. 改成 `xMidYMid slice`，观察画面怎么调整，并在表中找出裁掉的边。
3. 载入本地 SVG 文件或粘贴源码，设置一至六个像素尺寸，生成新校样。
4. 导出 JSON。每个节点附父级编号、viewBox、相对父级的矩阵、到根视口的矩阵、浏览器实测和最大相对差。JSON 第 2 版还包含嵌套视口在父级裁切后的范围。

留白按当前视口的单位计量。根级用像素，嵌套级用父级坐标。裁切按当前 viewBox 的单位计量，顺序都是左、上、右、下。画幅可缩放显示。表中边缘留白和裁切只计算当前视口。可见源区域取各层裁切后仍可能显示的 viewBox 范围，以源坐标的 X/Y/W/H 表示，完全被遮挡时显示「无」。图版中的编号与嵌套行号对应。斜纹是预览衬底，会透过留白和原图中的透明区域。

## 支持范围

根 SVG 须有正宽高的 viewBox。嵌套 SVG 须有 viewBox 及正数的宽高，可指定数值或 px 的 x、y。支持基本几何、路径、形状变换和纯色属性。输入元素通过白名单重建。图像、脚本、样式、链接、外部资源、组变换和不支持的元素会被跳过，并报告名称。根的 CSS 布局、原文件的 overflow 及继承样式不参与计算。此范围适合检查坐标和构图，复杂渲染以原始运行环境为准。

## 需求与参考

SVGO 的 removeViewBox 文档给出真实的响应式复用失败情形。删除 viewBox 后，SVG 无法按父容器缩放，在小容器中可能裁切。本项目把设计稿、目标容器和 SVG 坐标之间的推断做成可下载的对照，不进行源码优化。[SVGO removeViewBox](https://svgo.dev/docs/plugins/removeViewBox/)

- W3C SVG 2 第 8.2 节给出缩放、画幅偏置和对齐组合的等价变换。校样按此推导并逐层组合矩阵。[SVG 2 Coordinates](https://www.w3.org/TR/SVG2/coords.html#ComputingAViewportsTransform)
- MDN 分开说明 viewBox 的用户空间和 preserveAspectRatio 的对齐、meet、slice。交互保留原来的根设置或显式覆盖，表内区分坐标单位。[viewBox](https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/viewBox) · [preserveAspectRatio](https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/preserveAspectRatio)
- MDN 描述 getScreenCTM 将当前坐标系变换到 SVG 文档片段视口坐标系。本项目通过真实浏览器测量，再减去测量容器的位置和独立推导做对照。[getScreenCTM](https://developer.mozilla.org/en-US/docs/Web/API/SVGGraphicsElement/getScreenCTM)

## 验证

`node --test core-test.cjs` 运行无第三方依赖的规则测试。安装 `playwright==1.62.0` 与 `pillow==13.0.0`，并准备 Chromium 后运行 `python verify.py`。可用 `CHROMIUM` 指定浏览器二进制路径。

Chromium 156 用三种画幅和四种缩放，对根与嵌套各测一次，共 24 个矩阵，最大相对分量差为 6.74e-14。实际操作还检查文件导入、外联请求、报告下载、无效输入和重置。测试生成 [桌面](evidence/desktop.png)、[移动](evidence/mobile.png) 及 [运行日志](evidence/v3-browser.txt)。V1 经独立评审，V2 修复后与 V3 新诊断待独立复验。预览里的样图为项目原创。

[设计与迭代](DESIGN.md)
