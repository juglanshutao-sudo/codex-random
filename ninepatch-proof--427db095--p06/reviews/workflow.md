# 独立工作流评审 · 拉伸边线校样

首轮基线 `343b7daa`，Python 3.12.14、Pillow 13.0.0，项目路径与基线无差异。

## 盲看成品

在阅读作者说明或源代码前实际打开 `evidence/plate.png` 并另存首看笔记。左栏是灰色按钮原图及其四缘外的黑条。24×48 的洋红框收缩成中间的竖条，旁边的 120×56 大框很清楚。下方两组数值及说明给出左/右 11、上 7、下 11 像素，可直接比对。原图黑标的上下/左右含义无法仅靠图面推断。

## 运行与适用边界

已阅读 README、research、`nineproof.py`、`allocation.py`、`make_plate.py`、`verify.py`，并实查 AAPT2 的 `CalculateSegmentCount` 与 `NinePatch::Create`。独立副本执行 `python -B verify.py`，6 项通过。`python -B nineproof.py samples/btn_default_normal.9.png 24x48 48x48 120x56 11x18 --out ../own-proof` 创建四对文件和 JSON，依次显示 [11,7,13,37]、[11,7,37,37]、[11,7,109,45] 和空框。同尺寸恒等、左右固定段、失败时整批不落地均经本次测试。没有执行 Android 模拟器或 AAPT2 二进制。

以下反例用于美术向 Android 实现交接，输出目录需要事先不存在。

```sh
python -B - <<'PY'
from PIL import Image
im = Image.new("RGBA", (15, 15), "white")
for i in range(2, 14, 2):
    im.putpixel((i, 0), (0, 0, 0, 255))
    im.putpixel((0, i), (0, 0, 0, 255))
im.save("/tmp/p06-workflow-many.9.png")
PY
python -B nineproof.py /tmp/p06-workflow-many.9.png 26x26 --out /tmp/p06-workflow-many-out
```

实际返回 0 并产生内容框 [1,1,25,25]。清单每轴 13 段，乘积 169。Android 14 AAPT2 的源码明确在分区乘积超过 127 时返回 `too many regions in 9-patch`。本工具的整数坐标在自身模型内有效，但交付物没有告诉开发者这个标记源图不能用于该版本。验收时应能从 CLI 或清单读出此具体原因，且合法的 127 区资源仍可交付。此处是源码比较得出的平台结论。[AOSP NinePatch.cpp](https://android.googlesource.com/platform/frameworks/base/+/android-14.0.0_r1/tools/aapt2/compile/NinePatch.cpp)

首轮结论：实际 AOSP 按钮与金标通过。多分区时缺平台交接诊断，待复验。
