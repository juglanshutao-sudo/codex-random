# 独立排印及工具评审 · 角色排练分本

项目 `20261202-c7a91-P07`，独立任务 `/root/review_tools`，负责人 `/root/p07`。V1 对象 `8fb7a900b4413871020809100240826d76bdf27a`。盲看截图后，使用 `git diff --exit-code 8fb7a90 -- <项目目录>` 核对跟踪文件，检查 `part_model.py`、`cueparts.py`、`layout.css`、原创 TEI、HTML、JSON 和打印证据。

## 先看图片

在读取实现和 README 之前，单独打开 `evidence/print/desktop.png` 和 `mobile.png` 并向协调者记录观察。桌面上首先看见演员 Inès Vale 和剧名 The Last Ferry。直立大字和左侧竖线能辨认演员自己的两行台词，斜体“hold the light”能辨认前人的接词。第二处接词与合说之间有重复提示链接和两段动作，读者要再往下扫几行才能接上。手机场名正常折行，截图没有横向截字。标题、角色名和本场信息占据上半屏，第一屏仅能看到第二段台词的开头。这是单名评审者的视觉观察，不能作为演员群体排练效率的数据。

## 实际复现

```sh
python -m unittest discover -s tests -v
python cueparts.py cast examples/quay.xml
python cueparts.py build examples/quay.xml --role ines --out "$tmp/part"
diff -qr evidence/demo "$tmp/part"
python tests/print_check.py "$tmp/part/part.html" "$tmp/print" --chromium /usr/bin/chromium
```

10 项测试通过。演员表给出三名角色，生成 3 场 6 张卡，HTML、JSON 与 `evidence/demo` 逐字节相同。Chromium 156.0.8078.79 实际点击重复接词与返回链接，检查打印按钮及 390、320 像素布局并生成三页 PDF。`pdftotext -layout` 验证每场演员台词及附录返回位置。新旧截图的 SHA-256 完全相等，桌面以 `a4e18ec1`、手机以 `047ab0d1` 开头。自建双角色剧本可列出角色与导出第二位演员的接词，指定不存在角色退出 2。

## 需要修正

**中优先级：动作中的编者注和未定异文被发给演员。** 在 TEI 命名空间的 `TEI/text/body/div` 放入下面两段发言；执行 `python cueparts.py build play.xml --role b --out fresh`，查看第一张卡的 `directions`。

```xml
<sp who="#a"><p>Here I stand.
  <stage>Exit <choice><orig>east</orig><reg>west</reg></choice><note>EDITOR NOTE</note>.</stage>
</p></sp>
<sp who="#b"><p>I follow.</p></sp>
```

V1 退出 0，听到的接词为“Here I stand.”，但动作传成“Exit eastwestEDITOR NOTE.”。把整个 choice 换成单一文本 east 后仍输出“Exit eastEDITOR NOTE.”。这是演员实际看到的错误指令。TEI 明确允许在 stage 中嵌入 choice 与 note。普通台词递归过滤在 `part_model.py:66` 和 `:174` 的两条 stage 路径被 `content()` 的无条件 `itertext()` 绕过。应使用保留内联格式文本及尾随标点的动作读取，排除 note/fw 并对未决 choice/app/gap 报错。复测独立场内动作、前一人末尾动作、演员台词内动作三种路径，含注释的定本应输出“Exit east.”，含未决异文的版本应报告错误且不生成演员本。[TEI P5 · stage](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-stage.html)

结论为示例的台词层级、附录及三场打印可复现；接收带编者标记的动作仍需修正和复测。
