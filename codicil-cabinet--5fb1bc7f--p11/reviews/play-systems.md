# Codicil Cabinet 独立使用评审

## V1 · 调证、结案与回放通过，满额卷宗无法封卷

从 `/workspace/lab41-isolated` 执行 `git archive 49678983563529c483b85157e189f0593f3e4ca0:codicil-cabinet--5fb1bc7f--p11`，解压至 `/tmp/review-play-5fb1-frozen/P11`。先只看作者桌面与手机截图并记录[盲审观察](play-evidence/blind-first-look.txt)。截图能看见剩余印章、物证的费用和已开调查的结果。首屏提示先去补遗底稿；移动版起始归属在六张票据之下。

在冻结目录执行 `python3 -B browser_check.py --out /tmp/review-play-5fb1-frozen/p11-v1-ui`。Chromium 156 实际通过首案胜负、跨案、重开、存档与回放。另执行 `python3 -B /workspace/lab41-isolated/codicil-cabinet--5fb1bc7f--p11/reviews/play-evidence/v1-gameplay.py`，在独立浏览器窗口实玩第二案。390px 下完成交互，320px 的回放页实测文档宽度 320px。[自编操作与断言](play-evidence/v1-gameplay.py) · [原始输出](play-evidence/v1-run.txt) · [实际导出](play-evidence/v1-tide-finished.json)

- 第二案先划去 AAA，取雾号交接章得“梁海”，故第一轮为 B；塔顶过手签显示镜片“留在原处”，故第二轮为条件落空的 A；镜套交班簿显示最终镜片在梁海手中，故第三轮为 A。三枚印用完，余下开证按钮禁用。按 BAA、梁海/阿荻/梁海封卷成立。
- 重开同案保持所推三件物品的答案，只改报 BAB，判决驳回。把额外开证动作加到已封案存档末尾，界面拒绝导入。原档经确认可覆盖错误判决，刷新保持胜局，再后退一帧看到已开三证的未封卷历史。

### 长档边界

V1 接受并导入 1,500 次合法、可逆的“划去/恢复 AA”操作。此时仍剩两枚印、案件未封，正确填入 BA 和三件归属后点击签署，界面返回“操作记录格式错误或过长”。所有新增行动都超出上限。通常数步即可过关，这个边界问题主要影响长期反复做笔记或从他处导入已满的合法档。

验收时，用已达旧上限、仍未封卷的合法卷宗，应能保留调查并完成最后的判决；对超额非必要动作可以明确限流或压缩日志，旧行为回放应有明确语义。封卷后导入追加调查仍应拒绝。单纯增加常数会把同样的死路推迟。

## V3 可验能力差距

三案各自只有一个固定真相。最高两案的适应性策略可以在模型里对全部候选测试，但重开第二案总得到同一个 BAA。V3 可让玩家重遇同一批物证却面对不同可辨识的原卷，将案件版本与原卷标识保存到卷宗。对指定的两份隐藏原卷，应能实玩到前一条相同、后一条不同的物证，作出不同调查选择，复核各自的印章与判决，再把两份卷宗分别导入重放。

## 最终 V3 复验通过

最终 SHA 为 `ed65fcb497f2939728ea01f6a8cf53993d4796c7`。以 `git archive ed65fcb497f2939728ea01f6a8cf53993d4796c7:codicil-cabinet--5fb1bc7f--p11` 解包到 `/tmp/review-play-5fb1-final/P11`。重新打开 V3 桌面、手机入口及 T58 判决图，手机物证前可展开起始归属，抬头可见卷签，判决逐轮列出条款是否执行。

在冻结目录实际运行 `python3 -B regression_ui.py --out /tmp/review-play-5fb1-final/p11-ui`、`python3 -B check_capacity.py`、`python3 -B check_volumes.py`、`python3 -B check.py`，并用 `python3 -B /workspace/lab41-isolated/codicil-cabinet--5fb1bc7f--p11/reviews/play-evidence/v3-review.py` 走独立路线。[异卷实操](play-evidence/v3-review.txt) · [独立导出](play-evidence/v3-seed-S83.json) · [真实浏览器存档摘要](play-evidence/v3-ui-results.json)

- V1 满额死路已解决。导入 175,551 字节、1,500 条合法笔记的旧档，又开两证并正确签署，新档 1,503 帧，重载后回看第 1,502 帧仍有两证。超限做笔记和封卷后追加调查仍被拒绝。
- 白塔 T41、T58 在第一证同得梁海、第二证分别显示留在原处和发生转移，因此第三证选择镜套交班簿或末班签注。两案均在三个印章内分别签署 BAA、BBA；导入各自已完成的档后，中间帧和结局能正确区分。V1 实际存档映射为 T41。
- 另在 Chromium 156 的 390px 窄屏选择苗圃 S83。花 2+1+1 印调取暖房钥匙、地图墨迹及封圃存根，依次得唐满、唐满、条件落空，以 BBA 和 [0,2,2] 获胜。在同卷重开、错填 BBB 后被驳回，重新导入自己的胜局并刷新，可回放到封卷前的三证记录。实测范围内未发现阻止交付的问题。
