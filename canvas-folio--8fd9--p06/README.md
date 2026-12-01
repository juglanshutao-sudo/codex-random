# Canvas Folio

把装订顺序与扫描文件名分开管理。馆员在一份 JSON 清单中录入每页的永久键、页序、标题、尺寸和转录。Canvas Folio 将原图和 IIIF Presentation 3.0 清单整理为可以放在静态文件服务器上的目录。

[立项、馆藏实践与设计参照](CHARTER.md) · [实测与版本记录](EVIDENCE.md) · [直接阅读示例清单](demo/manifest.json) · [示例扫描](example/scans/scan-18.png)

## 试读一本册页

环境为 Python 3.12 与 Pillow。下面的命令在项目目录执行。示例《港口观测手册》为原创模拟馆藏，三页扫描含正反面、横向尺寸不同的 JPEG 与 PNG、两种语言的页签和逐页英文转录。文件名与输入数组均故意打乱。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python folio.py build example/inventory.json my-folio
python folio.py check my-folio
python -m http.server 8765 --bind 127.0.0.1 --directory my-folio
```

打开本机 http://127.0.0.1:8765/manifest.json 可读 JSON；打开包内 /images/a-verso.jpg 可查看对应扫描。在允许读取该地址与跨域请求的 IIIF 阅读器中载入 Manifest 地址。仓库预编译的 demo/ 可用同一命令启动服务。在网络发布时，把公共基址替换为实际托管目录，并配置允许阅读器来源访问的 CORS 响应头。

```sh
python folio.py build example/inventory.json release --base-url https://archive.example.org/harbor
```

将 release/ 的内容复制到该地址对应的静态目录。manifest.json 与 images/ 须保持相对位置。base_url 变化会改变公开标识符，发布后请保留相同基址。换序时只改 order。每次 build 都要求全新的目标目录。成功时 stdout 是含页键、标签、顺序、宽高、图片相对路径及转录数量的 JSON，状态码为 0。校验失败时 stderr 给出字段或页键，状态码为 1。参数用法错误为 2。

## 填写馆藏清单

参照 [示例输入](example/inventory.json)。每一个页面的 asset 路径都相对于该 JSON 所在目录；保持资产树稳定直至编译完成。PNG/JPEG 可混用。在输入时填入扫描系统给出的 width、height；程序会解码将要发布的副本并核对两者。图像字节原样保留。动画、多帧图像或需依赖 EXIF 旋转的扫描应先生成定向正确的单帧发布副本。

| 字段 | 约束或行为 |
|---|---|
| base_url | 完整 HTTP(S) 基址，可含 ASCII 路径段；可由命令行覆盖 |
| label | 非空语言映射，例如 `{"zh-Hans":["扉页"],"en":["Title leaf"]}` |
| rights | 使用规范的 http 机器可读 URI。支持 CC 4.0 六项许可、CC0 或 PDM 1.0，以及 RightsStatements.org 1.0 的十二项声明 |
| viewingDirection | left-to-right、right-to-left、top-to-bottom 或 bottom-to-top |
| pages[].key | 1–80 位小写 ASCII 字母、数字、下划线或连字符，以字母或数字开头；同册唯一 |
| pages[].order | 从 1 连续编号，数组物理顺序与扫描文件名不参与排序 |
| pages[].transcription | 可选语言映射。每段生成指向本页的 supplementing 纯文本注释。none 表示未标注语言 |
| pages[].asset | 相对普通文件路径；输入路径不能包含链接、盘符及父目录跳转 |

语言字段支持常用主语言、文字、区域与变体形式，另支持 none。check 面向 Canvas Folio 编译的目录，核对清单结构、注释绑定、顺序、重复页键、图片集合与实际图片尺寸。它不能从像素判断文字抄录是否正确或图像是否对应预期原件。逐页永久键沿用于 Canvas、Annotation 和图像 ID；页序只体现于 Manifest.items 的排列。未生成 Image API 图像服务，读者请求普通静态图像。任何宣称已在真实 FromThePage/机构馆藏服务上线的说法均超出当前实测范围。

## 复现

```sh
python -m unittest discover -s tests -v
python folio.py check demo > /tmp/canvas-folio-report.json
```

独立消费者测试使用 iiif-prezi3 3.1.1，建议另建虚拟环境以保留其 Pillow 依赖版本。测试临时启动仅绑定到本机的 HTTP 服务并为示例选择空闲端口。

```sh
python3 -m venv /tmp/folio-consumer-env
/tmp/folio-consumer-env/bin/pip install iiif-prezi3==3.1.1
/tmp/folio-consumer-env/bin/python evidence/probe.py
/tmp/folio-consumer-env/bin/python evidence/consumer.py
```

## 来源和许可

项目代码为原创，采用 [MIT](LICENSE)。示例清单、模拟观测文本和三幅新绘的记录页图像由本项目按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。示例字形使用 DejaVu Sans/Serif 字体栅格化，[DejaVu 字体授权](https://dejavu-fonts.github.io/License.html)。Pillow（HPND）、Python（PSF）、iiif-prezi3（验证依赖）均由使用方独立安装。项目没有复制 IIIF 规范、Cookbook 或馆藏图像。来源与具体借鉴见立项文档。
