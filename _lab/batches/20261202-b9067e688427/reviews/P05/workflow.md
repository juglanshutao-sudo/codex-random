# P05 独立工作流评审 · V1 需修订

评审对象是批次 20261202-b9067e688427、提交 bc898a02397504725edfb250c4d0876a0bd3454b 的冻结副本。以通讯作者身份使用桌面 Chromium，回签回复为评审模拟。先打开桌面和手机的截图，记录观察，然后才读使用说明。[盲看原始记录](blind-workflow.txt)

**高优先级：另一标签页修改角色后，仍可下载过期的投稿终稿。** 在同名构造稿把 LC-A 和 TY 分别回签，刷新确认 4/4。开着「生成声明」，下载一次终稿。在同站点第二页给 LC-A 增加 Validation，人数立即降为 3/4，LC-B 仍为已确认。首页收到「另一页已更改」通知，但模态框继续显示全部已确认，还能下载不带 DRAFT 的文本。两次下载逐字节相等，缺少新分配的 Validation；刷新首页后终稿按钮才禁用。V2 应在生成、下载时重新核对本地工作簿版本，并让正在打开的声明对话框显示变更。V3 应复验两页、两种排序和过期对话框，保证当前角色都获回签前无法导出终稿。[实测输出](workflow-evidence/run.txt) · [过期终稿](workflow-evidence/stale-export.txt) · [下载时的屏幕](workflow-evidence/stale-final.png)

**投稿样本和常规流程。** 导入 PLOS ONE 已发表的柳莺论文，本地显示 0/2 人确认，两名作者分别勾选 13、10 项，与论文公布的角色一致。尝试按角色交付时只能下载草稿，名单和共享角色可辨。非法作者数据被拒绝并保留稿件。导出同名作者复核单和工作簿、刷新及导入备份均成功。面向收件人的复核单列明当前角色和变化，但没有告诉对方如何返回同意或更正，也无稳定版本标记。若凭据与后续回复容易混淆，可在单据上附短回复指引和角色版本。[实测草稿](workflow-evidence/publication-draft.txt) · [复核单](workflow-evidence/original-slip.txt) · [出版方署名记录](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0257074)

**交付元数据。** 冻结版 project.json 的 project_id 是 role-proof--b9067e--p05。批次验收器要求 20261202-b9067e688427-P05。应校正标识并重新跑批次检查。个人角色在稿件级本地登记，不能据此推断实际论文作者已在本工具回签。

复验命令为 `python workflow-evidence/webcheck.py /path/to/role-proof /tmp/p05-v1-review`，从本报告所在目录运行。需 Python、Playwright、可执行的 /usr/bin/chromium 及本机回环。V1 脚本含对缺陷存在的断言。
