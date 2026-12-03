# P16 V3 独立终验 · 改口的渡船

20261202-cfd2505b6a / P16，review_language。冻结提交 `c5dea1e9a57760672359bd0c8a0b40bb104470e4`。Linux 6.18.64 x86_64、Chromium 156.0.8078.79、Playwright、Python 3.12.14、Node 24.22.3。先看实际终版桌面与手机图并留下印象，再从冻结树开本机 HTTP 服务，用 375×812 的真浏览器自首站完成三册和末册重玩。

**图面初读。** 词簿已写“每册独立取样，邻岸只供本册对读”。探词的两列用同一个祖形起步，能平行读出两套派生。第一册有可区分的 soke，雁湾截图有同归的 tom；图片本身把试算与船工实录分开。手机重查图中三站各有勾，旧归档在当前工作区上方。从 375 像素截图仍可见 nashira 折为 nashir / a 的排版局限，系同一表格单元内换行。

**控件实玩。** 通过可见按钮先问浮标，接着拿反序在尚未询问的灯罩上试算。此时询词按钮仍可按，探词给出的两列为 soke → soke → soki 与 soke → soki → sochi。按“从祖录重放”，末读隐去；键盘 Enter 推一步，刷新后仍只到第一步，再按一次才出现末读。实际询词后的反例明确指向 soki / sochi。第二册的反序把 nasi 读作 nashu，目标 nasu，改序后提交 mosu、shiru 过关。两处正好体现制造和消除环境。

末册第一次选尾鼻在先，得到 tom → ton → tson；重查后反过来做，得到 tom → tsom → tson。两次错误地按“唯一”都会遇到另一种解释的反馈，两次改为“无法判断”后都能凭 tsakan、lun 归档。终点当场显示两列不同的中间式和相同的 tson；无须清档才能比较。

**重查与归档。** 完成三站后回第二站点重查、刷新、展开“上次归档”，实际显示“末音圆唇 → 细音卷舌；封存词 mosu、shiru”。导航为“01 芦汊 ✓ / 02 石埠 ✓ / 03 雁湾 ✓”，第三册仍为“三渡归档”。重新启航后重新锁定后两站。V1 丢失归档勾的问题已关闭。此次流程未产生页面异常。

**复现。** 在项目目录执行下列命令。V1 的独立回放涵盖三册正反序、两解、错误封签和重查。V3 可手动在询灯罩前加做上述逐步试算、键盘推进与中途刷新，在第二册重查刷新后展开旧档，再回末册核两套派生。两个 Node 输出与冻结版 evidence 下对应 JSON 逐字相同。

```sh
python3 reviews/language-ferry-replay.py .
node tools/probe-audit.js > /tmp/ferry-probes.json
diff -u evidence/v3-probe-audit.json /tmp/ferry-probes.json
node tools/audit.js > /tmp/ferry-corpus.json
diff -u evidence/corpus-audit.json /tmp/ferry-corpus.json
```

终验通过。三册的有限语料、保留词、正确候选数 1/1/2、正常归档与重查均经核对。手机长词可优先留足列宽，避免被误读成音节划分。结果适用于这三个独立教学样本，未作真实语言重建或真人课堂成效测量。
