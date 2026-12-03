# P16 Last Words 独立终验

目标为双读双语诗写作，修改引句时能保留、重配原稿，并能重开与打印。/root/visual_first，冻结 8c6801e4fe5e89235cabdcd2153ec7ec93df083d，Git 对象逐文件临时副本。Linux x86_64、Chromium、Python 3.12.14、Node 24、pdftotext。分别在 1440×844 和 390×844 新浏览器实测。

**先看三张最终版画面。** 桌面及手机“Place the openings”都能依次选目标行和来源行，在下方看预演和完整新顺序。手机来源下拉框中的长句会省略，预演区仍显示实际配出的句子；确认、取消两个动作可见。修改引句时另有保留数量和未匹配行提示。

**新作和原问题。** 自创 Moon echo，最初引句为“潮|echo”换行“桥|echo”。两个 echo 各配不同正文 First rail、Night train，分别设置 ? 和 !，后一行分节。把引用改成“灯|潮”后空一行再接“echo|桥|echo”；默认按锚词保序迁移，预览报告4保留、1新增、无正文丢失。四行正确挂回各自的旧锚词，两个 echo 的次序、标点和分节保留。选择独立安排，把第一个 echo 指派给旧稿的第二个 echo，另一条自动交换；预览显示 Night train echo!，5 项已安排。保存后 ! 和分节随 Night train 移到中间，First rail echo? 移到末尾。再删中间“桥”，预览明确标出 L4 «日照旧 … 桥»；完整撤销恢复该原句。旧的按行号模式仍可选择和撤销。

**保存与打印。** 给新增“灯”填写“山上有”，实际下载 JSON、从文件选择器重开，并在刷新后核对。UTF‑8 文本保留两读、表层分节及引句的空行。点击 Print / PDF 按钮触发系统打印入口；另用 Chromium 实际生成两张宽度下的 A4 PDF，并以 pdftotext 检查正文“Night train echo!”“First rail echo?”，抽取读法“灯潮 / echo桥echo”、署名 River study 均在纸面，编辑工具未印出。桌面和手机无横溢。没有使用实体打印机。

原按行号错挂问题及新增人工重配工作流通过。独立复现 python /tmp/d79-queue/finalpress.py 16 8c6801e；日志 /tmp/d79-queue/V3-16.log，成品 /tmp/d79-final16opr5mpve。另跑 revision、placement 两套 Node 检查通过。
