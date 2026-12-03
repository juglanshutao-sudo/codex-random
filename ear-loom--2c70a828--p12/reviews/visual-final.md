# 分耳织谱 · 独立终验

批次 20261202-2c70a828。评审 visual，报 /root，Dot 未参与。受审版本 e8d1d2eb94d758bd055e0c67ea4af590f654181e，按该提交的 38 个文件重建独立副本。**先听、按条件记笔记、揭谱核对、导出再打开与分声输出均通过。**

先仅用 view_image 实看 evidence/v3 的 revealed-desktop、listen-touch、revealed-touch 三张成品图，先将观察报 /root。手机试听态没有音名、横轴或编辑框，显示「先听，再展开谱面」、四种听法和两栏听感。揭谱后第 3／7 拍的红色外圈和蓝色内菱形可以同时辨出两耳。手机拍号 01 下的红线是播放位置，03 的被选方框对应编辑器。截图中的听感为空，随后用独立交互实测确认保存与揭谱。

## 独立听记与实音复验

从明示的 ?listen=1 入口在 390 × 844 触屏使用练习谱 meeting-points.json，播放前验证可见正文没有 A4、拍谱与编辑区。循环试听下分别在合听和右独奏两种条件填写不同的左右栏标记。揭谱仍保留右独奏两栏，左耳图例明确写「静音」，右耳第 3 拍为 A4。切回合听得到先前的合听记录。下载完整 JSON 后，在另一独立浏览器上下文以收谱入口重开；切回右独奏并重载，两栏记录均恢复，谱面仍为隐藏状态。

实际从右独奏条件下载 WAV，读取 PCM 原始样本并独立用过零周期测频。左声道全段峰值为 0，右声道峰值 6500，第 3 与 7 拍测得 440.000、329.627 Hz。实测浏览器声音图在双耳时两侧有信号，换单耳时另一侧降至零。耳机核对音的四个时段左右最大值分别为 (6500,0)、(0,0)、(0,6500)、(0,0)，核对音与主试听互相暂停。全同音八拍的图形仍有内外双标记，左右独奏均把另一耳标为静音，覆盖 V1 两项视觉问题。

```text
revealed 右耳独奏 · 第 3 拍　左 静音 / 右 A4  legend ● 左耳静音  right note 右独奏标记R
WAV frames channels rate maxLR, Hz beats 3/7 48000 2 24000 0 6500 440.0 329.627
restored hidden condition 右独奏标记L 右独奏标记R
```

Chromium 156.0.8078.79，Python Playwright 1.62、Node 24，1280 × 920 桌面和 390 × 844 触屏模拟。执行 `python tests/measure.py`、`python tests/browser.py`、`python tests/unison.py`、`python tests/listen_first.py` 及独立 `python own-final.py`。另对四种听法实际导出并逐拍复核，未改谱的合听导出与归档练习 WAV 字节一致，损坏工程保留原谱。记录及自编产物在 /tmp/umber-visual-final-ear-loom--2c70a828--p12 的 measure.log、browser.log、unison.log、listen.log、own-final.log、own-notes.json 和 own-right.wav。

普通首页默认展谱；要避免首次暴露音名，使用直达收谱入口。听感文字为回归实验的识别标记。数字声道与文件实测支持上述结论，实体耳机／声卡输出与陌生听者的主观听觉分组未纳入本次审查。
