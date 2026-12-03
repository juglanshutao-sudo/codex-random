# V0 结果
用本机 Chromium 访问临时环回 HTTP 地址，Tab、Enter 激活下一页锚，浏览器后退回初始地址。随后导出两页 A5，逐页反查，锚 b 落第 2 页，锚 a 落第 1 页，“红线”可提取。原始字块、链接矩形、目标、坐标在 run.json，试印在 probe.pdf。执行命令为 python evidence/v0/probe.py。受管 Chromium 阻止 file URL，测试改用环回，这也是 README 给出的启动方式。该小样尚无法验证一页两物件位置及完整纸本版面；V1 继续实测。
