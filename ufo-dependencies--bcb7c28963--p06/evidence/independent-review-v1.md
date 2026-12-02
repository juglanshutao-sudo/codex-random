# P06 独立实用软件评审

审查者 `/root/tools_review`，开发责任人 `/root/p06`。2026-12-02 UTC，Linux x86_64 6.18.64、CPython 3.12.14、fontTools 4.61.1、Pillow 13.0.0。冻结树 `09597b8a1d4713ca7965daf87e0234bd29f89573`，源码提交 `301cd750121541c67e5357d6c06b6b4e3847f0cf`，登记提交 `f28a89f93367b01e5398cf3ec2f09a278d9bbd05`。按 git ls-tree 核对 11 个 blob，在临时目录复现。

## 目标及三项参照

独立检查可交接的组件子集。UFO3 定义 contents.plist 的字形名映射和 GLIF 的轮廓、组件、图像；FontParts 可提供图层的组件反向引用；RoboFont 的字形增删说明确认缺基字可能出现。分别用实例计数、层内缺件证书和外部重开检查这三项。[UFO3 GLIF](https://unifiedfontobject.org/versions/ufo3/glyphs/glif/) · [FontParts Layer](https://fontparts.robotools.dev/en/latest/objectref/objects/layer.html) · [RoboFont 字形维护](https://robofont.com/documentation/how-tos/adding-and-removing-glyphs/)

## 已验证

`python test_ufo_deps.py` 14 项通过。`python check_font.py /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf 1EA4 1EB3 00C1` 得到 11 个可达字形、10 次引用，3 个根展开的绘图指令相同。字体 SHA-256 为 57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e。

`python demo.py ../Quarry.ufo` 后 `python ufo_deps.py pack ../Quarry.ufo badge --output ../Good.ufo` 成功。用 UFOReader、RecordingPointPen 和独立 Pillow.load 重读，A、Aacute、Agrave、badge、tick 分别有 15、2、2、3、6 条绘图指令，图片 18 × 18 px。证书的组件出现数为 7。`python ufo_deps.py trace ../Quarry.ufo badge loopA --layer Pencil` 返回 1，并给出缺件 badge → Aacute → tick 和环 loopA → loopB → loopA。范围为指定层组件及图片；没有实际打开商业编辑器。

## 需修复：包含无法显示的图像仍取得交接成功证书

复制合法示例，仅改图像 IDAT 第一字节，重算该块 CRC，得到结构和校验值一致、内容不可解码的图片。

```sh
python - <<'PY'
from pathlib import Path
import shutil,struct,zlib
src=Path('../Damaged.ufo')
shutil.copytree('../Quarry.ufo',src)
p=next((src/'images').glob('*.png'))
d=bytearray(p.read_bytes()); k=d.index(b'IDAT')
size=struct.unpack('>I', d[k-4:k])[0]; end=k+4+size
d[k+4]=0; d[end:end+4]=struct.pack('>I', zlib.crc32(d[k:end]))
p.write_bytes(d)
PY
python ufo_deps.py pack ../Damaged.ufo badge --output ../InvalidImage.ufo
python -c "from PIL import Image; Image.open('../InvalidImage.ufo/images/registration.png').load()"
```

pack 返回 0，closed 为 true，verified.reopened_images 为 1。Pillow 抛出 OSError，broken data stream when reading image file。实物字节一致，但接收方无法显示所交的参考图。`ufo_deps.py:151–171` 检查分块而未解码像素，`ufo_deps.py:261–263` 再次比较原始字节。建议发布前用有界解码器读取像素并保留参考链与文件名。初审结论：字形交接通过，图片交接验证待修复、待新版本复验。
