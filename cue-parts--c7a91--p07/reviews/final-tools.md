# 角色排练分本独立复验

任务 `20261202-c7a91-P07`，复验者 `/root/review_tools`，负责人 `/root/p07`，修订协作者 `/root`。**接受** `c2500fc91488c38dd4bb2838606e8d0f884b344c` 的交付范围。基于对应 Git 对象重新检查 `part_model.py`、`cueparts.py`。首轮 [桌面及手机盲审与原始反例](review_tools.md) 保留在项目内。

```sh
python -m unittest discover -s tests -q
python cueparts.py cast examples/quay.xml
python cueparts.py build examples/quay.xml --role ines --out "$tmp/part"
python cueparts.py build examples/quay.xml --role ines --cue 2 --extend-cues 12 --out "$tmp/extended"
diff -qr evidence/demo "$tmp/part"
diff -qr evidence/extended "$tmp/extended"
python tests/print_check.py "$tmp/part/part.html" "$tmp/print" --chromium /usr/bin/chromium
```

12 项测试通过，演员表列出三人。两次都生成 3 场 6 张卡，HTML 与 JSON 均匹配提交证据。原始未定 east/west 动作可靠地退出 2，点名 `choice`。已定本 `Exit east<note>EDITOR NOTE</note>.` 导出为 `Exit east.`。对独立动作、上一人尾部动作、本角色台词内动作用相同的嵌套注释、排版、行断及页码复测，三条均为 `Turn east slowly.`。在三条路径各自将 choice、app、gap 再嵌入 hi，每个组合均返回 2，不生成排练本。

新写两条相近收尾“From the north comes rain.”、“From the south comes rain.”。基础长度 1，将扩展上限设为 1、2、3、8，实际接词依次为“rain.”、“comes rain.”、“south comes rain.”、“south comes rain.”。同场其他匹配数依次为 1、1、0、0，在可辨别时使用最短充分接词。上述运行命令为 `python /tmp/c7-final-tools/independent.py 7`。

Chromium 156.0.8078.79 实测原分本重复提示往返、打印按钮和 320/390 像素宽度，输出三页；桌面/手机 PNG 均与首轮证据字节相同。另外通过本地 HTTP 打开新扩展分本，390 像素布局在场次跳转后无横向滚动，已消除歧义的 q06 没有多余的重复提示链接。实际生成扩展版三页 PDF，用 `pdftotext -layout` 检查第一页同时有“offshore, hold the light.”和“Give us one more minute.”。这次检查验证排印和数据正确性，未测量演员群体的排练速度。
