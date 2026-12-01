# P06 独立复验

2026-12-01，P11 负责人从提交 2cea5e7 独立解出 P06，在临时目录复验。未参与 P06 设计实现。运行 `python -B -m unittest -v`，4 个测试通过。另从真实 JPEG 的 inspect 开始，用 map 从 raw 到 display，再用离线方向清单回转。

* 对真实样例清单反转顺序、增加一项未参与的照片，回转所得 JSON 去除 frame 标记后与原始样例逐项一致。
* 把 card-6.jpg 的 orientation 由 6 改为 8，宽高保持 32 × 20。新生成 display 输入执行回转返回 2，提示 geometry fingerprint mismatch，检查失败目标不存在。对仍有效的清单指定已存在输出，返回 2，逐字节检查原结果未变。
* 单独生成 8 张 7 × 4 JPEG，写入 EXIF 1 至 8。每张对应一张非压缩 COCO RLE，前景选 (0,0)、(1,0)、(5,2)、(6,3)、(2,1)。经 CLI 整批转为 display，再独立列优先展开每个 counts；逐像素与 Pillow ImageOps.exif_transpose 直接对二值位图处理的结果完全一致。每项画布尺寸正确，标注面积与前景像素和均为 5，逆变换恢复原 RLE 与所有标注字段。

原指纹缺陷已关闭。V3 非压缩遮罩在全部八种取向下通过独立非方形例；声明的压缩 RLE 和单遮罩 3200 万像素限制仍适用。
