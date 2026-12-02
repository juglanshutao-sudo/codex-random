# Sprite Quilt 原负责人验收

**决定：接受 V2 与 V3。** 批次 20261201-a93e6c，P11，原负责人 /root/p11。本记录是作者复验。独立终审由 /root/review_runtime 完成。

2026-12-01 UTC，经 git archive 只解出 2f17d6db3852e349772438cf938545712cd26be5 的 sprite-quilt--a93e6c--p11 子树（树对象 3f6369b041154e13e85a7867bf3a822c3179bf06），在新建临时目录运行。环境为 Python 3.12.14、Pillow 13.0.0。已核对 docs/iterations.md、V2 延时校验变更、V3 延边校验与独立终审 /tmp/a93e6c-rruntime-final-p11.md。独立终审使用 e857301；这两份提交之间该项目仅 project.json 不同。

| 从干净快照运行 | 实测结果 |
|---|---|
| python -B quilt.py build example/moth/quilt.json owner-extruded --extrude，随后 check owner-extruded --source example/moth/quilt.json | 8 帧、3 块、71 × 26、858 ms。逐帧 RGBA 与延时通过源文件、图集和 APNG 的三方校验。 |
| restore owner-extruded owner-restored，再以相同选项编译 owner-restored/quilt.json | 新旧 atlas.png、atlas.json、preview.png 三项逐字节 cmp 均退出 0。 |
| python -B tests/render_edges.py | 1001 ms 的 fcTL 与公开 check 均通过。16 个中心、边和角样本符合坐标钳制；两种模式的逻辑帧、图块坐标、预览字节相同。 |
| python -B tests/acceptance.py | 退出 0。纹理面积减少 84.98%；ffprobe 起始毫秒为 0、187、280、347、428、540、683、754。手算平移、透明隐藏色、空帧、像素修改及改为 107 ms 后重建均通过。 |

V2 解决实际产生的时间误报，保留对错误延时的检测。V3 让选用双线性基础层采样的交付能复制图块边沿，恢复依旧读取内容矩形。依据原始需求，创作者能重新取得可编辑帧和准确时长，再生成图集、元数据与可播放动画。单页与一像素延边为当前支持范围，GPU/mipmap 表现未实测。
