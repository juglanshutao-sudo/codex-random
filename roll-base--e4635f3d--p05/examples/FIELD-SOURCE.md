# 真实照片与复现

**jjbraun，10-1.NEF，CC BY-SA 4.0。** 2024 年发布的源帖将这份 NEF 单独以署名、相同方式共享许可提供。项目读取原帖，下载 32,792,525 字节 NEF 并解码。原始 NEF 的 SHA-256 为 `fe3ab721a372c5455915bfba7d97f435f687092b9d49b825845c808550a44137`。[原帖和作者](https://discuss.pixls.us/t/negadoctor-color-negative/43472) · [许可](https://creativecommons.org/licenses/by-sa/4.0/)

`field/10-1.tif`，`../evidence/field-map.png` 和 `../evidence/field/`、`../evidence/field-trial/`、`../evidence/field-adjusted/` 内基于照片的成品由本项目加工，继续使用 CC BY-SA 4.0。准备脚本采用 rawpy 的半尺寸解码，相机 RGB、单位增益、线性响应、关闭自动提亮，在线性域用 4×4 均值形成 754×504 的便携输入。`field.json` 保存上边缘两块片基、车头中性区、裁切及跨度；正片与接触表另外执行相对密度反转和 sRGB 显示编码。

从项目根运行以下命令重新处理许可原图。

```sh
python -m pip install rawpy==0.28.0
curl -fL https://discuss.pixls.us/uploads/short-url/KZvCiWklehPpNIz6Basjns2rPJ.NEF -o 10-1.NEF
python examples/prepare_nef.py 10-1.NEF regenerated.tif
python -c "import numpy as np,tifffile as t; assert np.array_equal(t.imread('regenerated.tif'), t.imread('examples/field/10-1.tif'))"
```
