# 需求、来源与可核对的差距

目标使用者是在指定密度上交接位图的界面美术及实现按钮的开发者。Android Studio 的既有流程允许拖动预览尺寸，查看伸缩区域和内容区，并提示有风险的边界。这是平台已记录的工作流程。对多尺寸交接的需求来自对这一流程的推断，未统计使用人数，也未做用户访谈。可观察改善是在一次执行后留下四组准确尺寸、可比对的图和坐标，每个尺寸可独立复查。

以下均于 2026-12-02 实际查看。

| 参照与查阅层次 | 已有能力 | 本项目选择与差距 |
| --- | --- | --- |
| [Android Studio · Draw 9-patch](https://developer.android.com/studio/write/draw9patch)，阅读创建步骤及 Show content / Show bad patches | 编辑标线并在预览检查内容区、危险伸缩纹理 | 批量命令导出图和逐段整数坐标。未实现编辑器及自动纹理风险检测。 |
| [Android Drawables overview](https://developer.android.com/develop/ui/views/graphics/drawables#nine-patch)，阅读 NinePatch 章节的多段、可选内容边说明及按钮例 | 解释可重复的像素、保留相对段长与选用底边/右边的内容约束 | 实现分轴解析与缺省包络；渲染限定单密度最近邻。 |
| [AAPT2 · NinePatch.cpp](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-14.0.0_r1/tools/aapt2/compile/NinePatch.cpp)，下载并阅读 FillRanges、PopulateBounds、Create | 由中性边颜色识别黑线并计算固定内距；拒绝多段 padding，允许红色 optical bounds | 复核内距及无标记回退；本项目定位错误坐标，暂不支持红线、资源编译、完整设备适配。 |

## 输入素材

[Android 9 源按钮](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-9.0.0_r1/core/res/res/drawable-mdpi/btn_default_normal.9.png)，从 tag `android-9.0.0_r1` 下载原始 26×50 RGBA 图，原样保存在 samples。SHA-256 为 `29ae204f14ec1ed538adb3950a7dc12b85bb46040ea364e1b551b3782cb0b854`。原图和相关预览的素材来源为 Android Open Source Project，[Apache License 2.0](samples/LICENSE-AOSP.txt)。所有标注、排版、算法实现与金标均在本项目制作。报告图由 make_plate.py 读取实际 PNG 重建。

## V2/V3 平台实证 · 2026-12-03

重新核对上述 AAPT2 源码的 CalculateSegmentCount、NinePatch::Create 和 PopulateBounds，并取得 [Google Maven 官方 Linux AAPT2 8.2.2-10154469](https://dl.google.com/dl/android/maven2/com/android/tools/build/aapt2/8.2.2-10154469/aapt2-8.2.2-10154469-linux.jar)。下载包 SHA-256 为 `80c4ce1dbad130ef5600f46c911318d3eff87698425e1aa94c40712d8d8cb2f1`，可执行文件报告 `Android Asset Packaging Tool (aapt) 2.19-10154469`。该程序仅作为本地比较工具使用，目录内不分发 SDK 二进制。用户可从自己的 Android SDK build-tools 取得 aapt2。源码的 127 分区限制和真实可执行文件在本项目三组边界上相符。[实际编译日志](evidence/compiler-boundary.txt)
