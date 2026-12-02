# P12 第九封信 · 独立产品与盲视觉审查

**复验通过。** 初审提出的日期、存档恢复与收件人箭头问题已全部关闭。 四种结局及证据归属实测吻合。初版的三个日期承诺彼此冲突，并且损坏一条当前存档会导致完整归档被静默覆盖。

独立任务 `/root/review_visual/P12-product`。初审冻结提交 `4ecf1da41ea2f86a296dc773b8b8be704c57f15b`，复验提交 `c8f4f4393a2a9b433a1a38ff736be3bd8d4d1972`。Linux x86_64、Python 3.12.14、Node 24.22.3、Playwright 1.62.0 和 Chromium 156.0.8078.79。产品测试在 `/tmp/visual-7f42/ninth-envelope--7f42--p12` 私有副本执行。

## 初次接触

审查时先单独打开冻结版 desktop.png、mobile.png 和 mobile-reply.png，并记录观察。桌面左侧档案卷宗和右侧单信展示明确说明总共四次寄出，纸带小样容易辨认；三位收件人的名字与职业并列，读者可以按自己的判断选择。移动端在长信前给出跳到地址的入口，May 用围裙和餐具解释磁带的尺寸，回信与 Ada 的来信声音可以区分。进入下一信的按钮醒目。桌面、移动同样出现一个问题：三个收件人行最右的符号看似小方框，读者无法从符号识别去向。观察记录后才打开源码。

## 实际路线与证据

源码核对了 `story.js` 的四物十二份基本证词、三种合证发现与保守结局，`engine.js` 的按信件前缀重建，以及页面写档和重读。独立脚本用 320×700 Chromium 实际投递如下四次完整阅读，每轮刷新当前信、从通信册重开第一封证词、选择最终处置。封存四卷后逐一确认档案结局及第一位证人。一轮的早期回信在后续发现出现前后逐字一致。该作品的交付形式是可回读的本地档案，首版没有文件导出入口。

| 寄件次序（工程师 Orla、厨师 May、职员 Ivo） | 最后可选处置 | 实际封存 |
| --- | --- | --- |
| Orla、May、Orla、May | 试听、召集饭桌、留案 | An hour of crockery |
| Ivo、May、Ivo、May | 召集饭桌、留案 | The thirteenth saucer |
| Orla、Orla、Ivo、Ivo | 归还、留案 | One parcel collected |
| May、Ivo、May、Orla | 留案 | A space in the register |

把自己的规则预测与全部 81 个收件排列比较。第一和第三件交给 Orla 可识别试听副本；第二和第四件交给 May 可使饭桌发出邀请；第三和第四件交给 Ivo 可让他用寄存单行使归还权。三种特殊处置各覆盖 9 条，普通处置覆盖 81 条。现实行为包括分组不完整时隐藏对应处置、第四件的收件人决定最后一信开头、饭桌轮选择留下实地汤会与停播表决、归还轮则交由受托人推走铁盒。未发现把未来信件的知识泄到过去回信。

- `node tools/verify.cjs > /tmp/visual-7f42/p12routes.json` 与 `diff -q evidence/routes.json /tmp/visual-7f42/p12routes.json` 均返回 0。
- `python tools/browser.py --output /tmp/visual-7f42/p12-screens` 验证 1360×900 的键盘、两份结局重开，以及 390×844 触控选 May 后刷新，页面无 JS 异常。
- `python /tmp/visual-7f42/test12ind.py /tmp/visual-7f42/ninth-envelope--7f42--p12` 实测上表、81 路预测、坏存档与浏览器拒写。320px 视口实测文档宽 320px。模拟拒绝写盘后会出现留在本标签页的提示，并可继续读下一封。报告覆盖桌面 Chromium 和模拟触控，未对实体手机或真实读者进行可用性访谈。

## 初审问题

1. **中，所有分支的时间线。** 开头在 1984 年 6 月 18 日（周一）声称周四开亭；第四封在 21 日（周四）说次日开亭；最终指示在 22 日（周五）又说明天开亭。三处分别对应 21、22、23 日。源码见 `story.js` 第 33、76 行及 `app.js` 第 146 行。将三处对应到同一开亭日期即可复核。
2. **中，局部损坏连带丢失完整档案。** 封存四轮后只改坏当前通信的收件人，再刷新，四份完整档案全部从柜子消失。下一次合法寄出后，磁盘中 cabinet 的长度也从 4 变成 0。以下浏览器控制台操作可以在一次性测试副本验证：`let k='bell-house.ninth.v1',s=JSON.parse(localStorage.getItem(k));s.active.route=['stale'];localStorage.setItem(k,JSON.stringify(s));location.reload()`。应分别加载 active 和 cabinet，并保留能解读的封存记录。
3. **低，投递符号缺字。** 两种尺寸右侧都呈现窄框，源字符为 U+2197，按钮姓名和职业仍可读。将此小图形改为可靠路径或 CSS 箭头，再检查实际截图。


## 修订版复验与签署

在修订提交的新副本，用 `python /tmp/visual-7f42/p12corrected/recheck.py /tmp/visual-7f42/p12corrected/ninth-envelope--7f42--p12` 重新走完上表四条路线、重开封存信件、穷举 81 种投递。任选原有留案阅读，从其第一件重寄，选择 Orla、May、Orla、Ivo 后转入试听，来源卷仍是留案；共有五卷。只损坏当前收件人后，刷新能打开全部五卷；再寄一次后，本地磁盘的 cabinet 仍是五卷。另一个拒写会话从 Ivo 的回信继续读下一封，没有页面异常。

正式浏览器脚本还从第三件分支，改变单个收件人，使原两件的归属与时间顺序保持；测试读到各证人保管物件，另起分支后从柜内恢复先前阅读。程序也把已损的额外封存记录夹在四份完整记录中，再次刷新，剩下的四份完整记录逐项相同。周一信写周五开亭，周四信写明天，周五信写今天中午，三个实际页面对应 1984 年 6 月 22 日。新渲染手机图的三个收件按钮旁均有可辨识 Send 与线条箭头。修订版 `python tools/browser.py --output /tmp/visual-7f42/p12corrected/ui` 返回 0。此版的选择准入和后续变化可对照 storylet 的前置条件与效果概念，实际读者体验仍限本次独立审阅。[Emily Short 对 storylet 的说明](https://emshort.blog/2019/11/29/storylets-you-want-them/) · [ChoiceScript 对早期决定影响后文的介绍](https://www.choiceofgames.com/make-your-own-games/choicescript-intro/)

独立复验签署任务 `/root/review_visual/P12-product`。
