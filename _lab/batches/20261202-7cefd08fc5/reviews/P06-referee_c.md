# P06 Yardstick Finish 独立评审

角色为 referee_c，提交 971bc0b0，证据基于 v1 冻结副本。

## 视觉盲审先验观察

先用 view_image 分别看 desktop-receipt.png、mobile-ledger.png、mobile-receipt.png，只知道俱乐部需要纠正参赛记录、计圈并查看最终名次。桌面上右上角橙色 Edit race sheets 是能立即发现的编辑入口。列表通过 =1、3 清楚显示并列名次，能读到 Paper Gull 实跑 2 圈、按 3/2 修正以及 1800 秒的结果。移动端单列排序清晰，选中的浅绿行可见，算式需要滚动一屏。四条 Held 的具体原因没有出现在初始列表，能否定位并修正需实操验证。截图中只有 PROVISIONAL，俱乐部正式确认名次或处理悬置记录的下一步并不明显。

## 独立操作与结果

运行 `python -B verify.py`，7 个评分测试通过。运行 `python -B verify_browser.py /tmp/refc7/p06views`，1280×880 与 390×844 的 Chromium 均完成查看并列凭据、切换普通计分、错误表头恢复、载入参赛表、补 PN 后全场改用 6 圈、下载 CSV 并复读 8 艇。两种尺寸的浏览器都能点选搁置艇查看具体原因。页面和导出均使用暂定成绩的领域术语。

独立创建如下三表，打开 `python yardstick.py serve --port 8765`，点击 Edit race sheets 后粘贴。保留前导零，按 By line sighting 观察顺序。

```csv
group,start
A,2026-02-01T10:00:00Z
```

```csv
sail,boat,group,pn
001,Alpha,A,1000
002,Bravo,A,1000
```

```csv
sail,finish,laps,status
001,2026-02-01T10:30:00Z,3,FIN
002,2026-02-01T10:20:00Z,2,FIN
001,2026-02-01T10:10:00Z,1,FIN
```

实得 Bravo, line 2, 1200 s，然后才是 Alpha, line 3,1, Held。打开 Alpha 凭据正确列出 Record 1 · line 3 和 Record 3 · line 1。列表按输入顺序中第一个序号为整艇排序，所以未按最早冲线排序，尤其影响核对乱序重复记录的裁判。若维持一艇一行，按该艇最早的有效冲线序排序；凭据仍应保持原记录号方便追溯。复验改变 CSV 输入次序，Alpha 仍在 Bravo 之前、两条准确记录仍可见。

删除末行重算后两艇均 =1、1800 秒。Bravo 是 1200×3/2，Alpha 是 1800×3/3；两条有效结果符合手算。刷新后实测回到 DUSK SERIES · EXAMPLE RACE，4 scored/4 held。README 已说明此版仅在打开期间保存编辑，但现场纠正的三张输入表无法直接导出重开，CSV/TXT 成绩单不能当作三张原表重新载入。建议让裁判可保存和重开修正后的比赛副本，或在编辑框明确提醒离开前保留三张原表。当前浏览器测试支持暂定成绩，不涉及正式签发最终赛果。

## 终审 · V3 e17db210

先看 evidence/v3/desktop-decision.png 与 mobile-audit.png，再用两种屏宽打开真实界面。裁决弹窗可查原冲线记录、填裁判与理由；手机凭据可区分 used for scoring 与 set aside 并展开原证据。

- `python -B verify.py` 与 `python -B verify_rulings.py` 共 13 项通过。`python -B verify_review.py` 重跑首轮 Alpha/Bravo 三表，顺序为 Alpha001、Bravo002，调换输入行也保持；修正后三表以副本保存、刷新、重新载入，保留原精度 0.01、两艇仍 =1 / 1800.00。原排序和持久化工作流两项关闭。
- `python -B verify_browser.py /tmp/refc-final/P06-verify_browser`、`python -B verify_ruling_browser.py /tmp/refc-final/P06-verify_ruling_browser` 分别在桌面/移动 Chromium 通过。实测裁决 7 号后共同圈数 8、East Wind 为 1885 秒，保存/重开，拒绝指纹不匹配副本，源改变转为 stale，改裁 8 号为 1908 秒，再撤回恢复 4 艇计分。全部三次裁决留痕可查。
- `python -B yardstick.py replay examples/dusk-ruled.yardstick.json` 给出 East Wind 第一、1885 秒，以及来源指纹与操作人。额外通过 unpack_copy 载入样例，再从 entries 与 finishes 两表删除 GBR 09 的全部记录：5 艇计分降为 4，历史中的艇仍列出、标记 unregistered sail / stale ruling，原裁决 1 条仍在；恢复两张确切原表后重新成为 applied / 1885 秒。

暂定名次和可复开裁决记录已经可用。文档明确本地指纹、裁判身份字段及可编辑副本的用途，正式签发由俱乐部处理。本轮未发现阻塞。
