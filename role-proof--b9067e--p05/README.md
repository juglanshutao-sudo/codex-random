# 作者贡献回签簿 · Role Proof

通讯作者可把一篇稿件的 CRediT 分配与收到的回签放在同一份工作簿中。每位作者保留自己的短标识和历次回签的角色快照。改动角色后，名单会标出需要重新核对的人，复核单会列明增删项。所有作者的当前角色均获确认后，即可导出按人或按角色排列的英文贡献声明。

## 启动

在本项目目录用 Python 3 运行以下命令，在浏览器打开 http://127.0.0.1:8000 。使用同一浏览器和地址可以恢复上次的工作簿。应用没有网络资源、包安装或账户依赖，联网发布与多人同步均不属于本地工作流。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

1. 初次打开会看到构造示例《潮间带声景的季节变化》。选中林澈 **LC-A**，可见其上次回签后新增了审阅修订。另一位同名作者 **LC-B** 的记录仍为已确认。
2. 选中一位作者，勾选角色，点 **下载复核单**。将单据交给该人核对，收到回复后点 **记录回签**，填写出处，例如邮件日期或会议记录编号。程序会保存当时角色、登记时刻与依据。时间显示为 UTC。
3. 点 **生成声明**，选择按作者或按角色。仍有待核对者时，草稿会列出其姓名和短标识。全部完成后可下载投稿文本。短标识会随名字导出，便于区分同名者。
4. 用 **备份** 下载含历史的 JSON。点 **新建** 输入自己的稿件，随后用名单旁的 **＋** 添加作者。**打开** 可载入已有备份或项目随附的公开实例。打开与新建都会替换当前稿件；需要保留的稿件请先备份。

![桌面示例](demo/desktop.png)

[手机界面](demo/mobile.png) · [终稿预览](demo/statement.png) · [逐人复核单](demo/review-LC-A.txt) · [按角色的草稿](demo/draft.txt) · [全部回签后的按人投稿文本](demo/final.txt)

## 实例与数据边界

- [同名构造示例](examples/same-name.json) 包含四位虚构作者、三条构造回签，当前两人需要处理。LC-A、LC-B 共享 Investigation，LC-A 新增一项审阅修订。测试脚本还会增加 Validation，复现该变动的备份见 [roundtrip.json](demo/roundtrip.json)。
- [柳莺论文公开实例](examples/leaf-warblers.json) 来自 Deoniziak 与 Osiejuk 于 2021 年在 PLOS ONE 发表的论文。依据文章 Authors 页的角色列表录入两人、13 与 10 项贡献。短标识为本工作簿编制，回签历史留空，导入后应有 2 人待确认。原文 © 2021 Deoniziak, Osiejuk，以 CC BY 发布。本项目将公开署名与贡献词转换为本地 JSON。[原始论文与授权](https://doi.org/10.1371/journal.pone.0257074)
- 这里的回签是通讯作者依据外部回复所做的本地登记。系统不验证回复真伪，也不代表作者批准终稿、授权投稿或符合某刊的署名资格。返回最近已签的同一组角色会恢复已确认；再次修改会重新计算差异。清空角色无法登记回签。移出人员时会同时移除其本地历史。
- 自动保存以浏览器站点为单位。清理该站点、切换端口或使用无痕模式均可能失去本地记录。JSON 备份可跨浏览器恢复；导入先核验完整文件，未知角色、重复标识或异常历史会保留当前稿件并给出错误。登记适合一人一页操作。工作簿 JSON 可人工修改，应结合原始回复保存。

## 需求证据与参照

以下网页于 2026-12-02 打开核对。直接观察为发布方给出的流程、字段及示例；关于替换人工对表可节省时间的判断未经团队计时实验。

| 资料 | 直接观察 | 当前借鉴 | 尚存差距 |
| --- | --- | --- | --- |
| [NISO 实施说明](https://credit.niso.org/implementing-credit/) | 一人可承担多角，多人可共享角色，建议参与者有机会审阅分配。 | 14 个英文受控词、逐人快照、按角色反查。 | 可选的贡献程度及 JATS 词汇标识还未纳入工作簿。 |
| [PLOS 作者政策](https://journals.plos.org/plosone/s/authorship) | 提交人负责填报贡献，各作者应事先讨论并同意。 | 逐人复核单、记录依据、待确认时限制终稿输出。 | 由人线下收集回复，不能替代期刊的终稿确认流程。 |
| [Taylor & Francis JATS 指南](https://jats.taylorandfrancis.com/jats-guide/topics/author-contributions-credit/) | 每个贡献者可关联带规范名称及 URI 的多个 role 元素。 | 给作者保留独立键，英文导出使用可反查的规范角色名。 | 当前输出 TXT 与本地工作 JSON，尚未生成该社的 JATS XML。 |

批次开工的目录和登记比对找到了 orcid-roll。其对象为 Crossref 标识归并，当前任务以团队给出的短标识为身份依据，比较投稿前不同版本的角色分配。以上近邻描述来自批次检索记录。默认示例、界面、图标与截图由本项目制作；角色术语来自 NISO，中文短释为本项目界面用语。源码与自制素材许可见 [LICENSE](LICENSE)。

## 复验

模型测试使用 Node.js 18+，V0 使用 Python 3 标准库。浏览器验收另需 Python 3.10+、Playwright、已安装的 Chromium 和可显示中文的系统字体。缺少 Playwright 时可用 `python -m pip install playwright`。默认 Chromium 路径为 `/usr/bin/chromium`，其他系统可通过 `--chromium /path/to/browser` 指定。测试会启动仅绑定回环地址的临时 HTTP 服务。

```sh
python tests/v0.py
node tests/model.test.js
python tests/browser.py
```

若需另存本次截图、浏览器真实下载的备份与文本，运行 `python tests/browser.py --artifacts /tmp/role-proof-demo`。检查桌面与 390 像素手机布局、键盘焦点、回签及刷新、单人失效、导入失败的恢复、同名拒用重复 ID、双向声明、所有回签后终稿放行。[阶段日志](LOG.md) · [原始验证](evidence/verification.txt)
