# 工作室记录

**意图。** 把镜子藏在画面里。让人先看到一个有重量的轮廓，再在放大的印版上看到它其实是许多条擦肩而过的光线。近日电点选留白与单尖，缝线把两束高亮放在对角处，残像把曲镜切开缺口、压成几层重叠的薄片。三幅尺寸和纸边相同，读者可以并排比较。

**实查参照，2026-12-01。**

- Wolfram MathWorld 的 Circle Catacaustic，逐项看其平行光肾形线方程及圆心发光点的退化。这给圆镜的相邻射线交点提供了独立解析基线。我们的作品只绘制有限路程内的正向分支。[原文](https://mathworld.wolfram.com/CircleCatacaustic.html)
- Pharr、Jakob、Humphreys，PBRT 第四版 §9.3.3，查镜面反射保留切向分量、反转法向分量及其方向约定。实现使用朝向镜面的入射传播向量。书中的三维材质与能量模型超出本次二维印版范围。[原文](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission)
- Cleveland Museum of Art 藏 Moholy-Nagy《Untitled》(1939)，查影像材质、纵幅尺寸、作品说明与图像描述。受斜向构图、网孔与线材多层曝光的启发，使用不等透光率、相错的三色角度及大面积暗部形成深浅关系。未临摹或使用馆藏图像，纸纹和颜色来自配方。[馆藏](https://www.clevelandart.org/art/1992.10)

**验收。** 最大风险是把少量光线的交错误看成包络。先以圆镜和抛物镜与解析解逐点对照。圆镜容许的绝对误差为 3e-5，257 点时仍有 4.42e-5，改用 513 点复验，得到 1.11e-5。再进入三张静版、单个循环的分色和裁切。艺术方向选择暗场摄影版与暖白纸边，便于观众在同一展幅内观察薄结构。此项目为离线渲染，没有应用界面。

| 阶段 | 目标和动作 | 原始证据 | 仍待观察 |
| --- | --- | --- | --- |
| V0 | 解析半圆和抛物聚焦，反向/平镜/发光点重合检查 | ../evidence/v0-probe.json；probe.py | 从数值焦点到可辨识的图版 |
| V1 | 以三个镜面配方分别制作印版；偏心光源绕角逐帧重算，形成连续动画 | ../editions/；../evidence/triptych.jpg；../evidence/v1-verify.json | 交由独立评审实测；单次反射后可穿过镜面 |

实际构建使用 Python 3、NumPy 2.3.5（BSD-3-Clause）、Pillow 13.0.0（MIT-CMU），系统 DejaVu 字体只用于渲染。构建产物中的字形已光栅化。所有光线和纸纹均由本项目生成。MIT 条款见根目录 LICENSE，印版许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。
