# P08 独立评审

评审 ID referee_d。基线 34ae30a2。先开 desktop.png、narrow.png，再看实现。

盲审首印象：纸色、墨绿与橙色选区近似实体印刷品。跨幅图、行列号、导出入口同时可见；手机在图前收拢纸张选项。图中的相邻纸张重叠区域边界并不明显，需靠坐标与 PDF 核对。

## 主流程及导出

从冻结副本运行 `python verify.py --stitched /tmp/refd-P08-stitched.png`。独立 PDF 渲染检查了 733543 个像素，未覆盖为零，重拼平均 RGB 绝对误差 1.1637，4 条接缝、16 个印刷十字。运行 `python check_studio.py /tmp/refd-P08shots`，桌面和手机均完成选图上传、宽 465 mm、键盘选择 R2C2、下载并重开四页 PDF、错误后检查。未做实物打印。

## 需修正：空上传文件生成可下载的另一幅海报

用 `touch /tmp/empty-poster.png` 创建空文件，在网页选它并点 Lay out sheets。浏览器显示文件名 empty-poster.png，状态却变为“460.0 × 331.4 mm · ready to print”，4 sheets · landscape。点击 Assembly PDF 下载，独立用 PyMuPDF 重开显示 1 页，内嵌 1009 × 727 的样例图；版面写 460.00 × 331.44 mm，4 sheets，12 mm overlap。空文件的 base64 表示是空串，服务端把空串视作未选文件。提交成功可能浪费四张纸。复验要求：未选图片可继续使用样例；显式上传空文件须清楚报错，无可下载印张；随后重选有效图片可恢复。

纸本拼装手册还要求使用“indicated paper”，但此 PDF 标的是成品尺寸、张数、搭接量，量尺说明单独写 A4；印张用纸与朝向要从 manifest 或 PDF 页面属性获得。可将印张纸规或页面毫米尺寸和朝向列在地图的页首，便于交给打印人员。

## V3 独立终审（a40e7556）

先看最终桌面与窄屏截图。横、纵搭接带都已用斜线示意，单页补印按钮跟随所选页号。随后在冻结副本运行。

- **空文件问题与纸规说明问题均已关闭。** `python check_upload.py` 实际依次操作不选文件、选择空图、换回有效图。空图报告“The selected image is empty”，下载链接为 0，换回有效图再次 ready to print。重开 Letter 版 assembly.pdf 可读“Tile stock: Letter | 279.4 x 215.9 mm | landscape”。独立用 pdftotext 重开 README 的 A4 拼装图，页首列 297 × 210 mm、landscape。
- **补印通过。** `python reprint.py examples/v3/tiles.pdf R1C2 R2C2 --out /tmp/refd-v3-replacement.pdf` 输出“2/4 sheets (R1C2, R2C2); matched manifest SHA-256”。独立用 MuPDF 重开两份文件，按每页文本核对 R1C2、R2C2，纸面矩形以及默认 DPI 的全页像素，分别与原件第 2、4 页完全一致。`python verify_reprint.py` 还覆盖无图源的九页归档、旧清单、同名输出和非法页号；`python verify.py` 的原图 733543 个像素均有覆盖。`python check_studio.py /tmp/refd-shot-v3-p08` 在桌面与手机实际补印 R2C2，补印与原页渲染一致。

软件输出与读回通过。比例和对位的物理精度仍需按项目说明在实际打印机上用量尺测量。
