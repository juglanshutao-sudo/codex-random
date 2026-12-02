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

## 冻结 V3 最终独立复验（2026-12-02 UTC）

冻结树及本目录修订 `e513a1e8d8a507ae34851c56ec87d88fa1414c16`，按 Git blob 核实 16 个文件后隔离运行。CPython 3.12.14、fontTools 4.61.1、Pillow 13.0.0。`python test_ufo_deps.py` 本次 19 项通过。

- 用上轮留下的 Damaged.ufo 原样执行 `python ufo_deps.py trace Damaged.ufo badge`、`python ufo_deps.py pack Damaged.ufo badge --output bad-original-out.ufo`。两入口均返回 1，closed=false，指出 registration.png 及 badge → Aacute → tick；输出目录未创建。原问题关闭。
- 另用 Pillow 制作 7 × 5 的红、蓝、绿三帧 APNG，替换源 UFO 的 registration.png。pack 返回 0，证书列三帧；从导出文件逐帧 seek/load 读到 (255,0,0)、(0,0,255)、(0,128,0)。再只把最后一个 fdAT 的 zlib 头首字节改 0，重算该块 CRC。独立读器能加载前两帧，第三帧报错。对这个源再跑 trace 和 pack，均返回 1、定位到上述引用链，未发布目标目录。
- 对静态图以及动画图的成功导出，分别以两个独立 UFOReader 打开源与成品，逐字形用 RecordingPointPen 和实际属性接收对象读回。两边 A/Aacute/Agrave/badge/tick 依次为 15/2/2/3/6 条指令，共 28 条。全部指令、参数及载入属性相等。另在单独的 CLI 进程入口用 unittest.mock 替换输出 GlyphSet.readGlyph 的读回值，仅把 A 的一个 addPoint 的 X 坐标增加 1，输入字节保持原样。程序返回 2、定位到 A，临时字形包未发布。
- `python check_font.py /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf 1EA4 1EB3 00C1` 重获 11 个字形、10 次组件引用、三个完全相同的展开几何。

最终复验结论：通过。静态图损坏、多帧末帧损坏、实际绘图指令差异均阻止错误交付。正常输出可由独立读器重开。受测编辑语义限于声明的 UFO 单层组件及图像范围；本轮未操作商业编辑器。责任人仍为 `/root/p06`。
