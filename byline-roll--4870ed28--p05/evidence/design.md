# 署名流向 · Byline Roll

发布说明维护者在接受一份新 .mailmap 前，需要核对同一批提交的作者署名。常见误判是把多个短日志统计列表相减。两个身份的提交数可以彼此交换而总数和各人净计数都不变。这个项目报告按 (旧身份,新身份) 的流、每股流的真实 commit、合并与拆分，并用 Git 自身解释姓名和地址。

已核读的参照及影响

1. LLVM 的映射文件先说明作者怎样提交姓名拼写与邮箱修订，再给出只改邮箱的双地址组合。输入用现成的 .mailmap 文件，保留 Git 合法的单项改动。[LLVM .mailmap](https://github.com/llvm/llvm-project/blob/main/.mailmap)
2. NumPy 的映射文件说明 shortlog 查重，并指出姓名限定何时有用。测试用同一邮箱、不同显示名，检查拆分不会吞掉同邮箱的第二人。[NumPy .mailmap](https://github.com/numpy/numpy/blob/main/.mailmap)
3. Git 自测 t4203 的 --stdin 用例同时检查未命中与命中的联系人，顺序保留。用它的接口批量提交原始身份，两套规则各一次；输出转移是项目自己的工作。[Git t4203](https://github.com/git/git/blob/master/t/t4203-mailmap.sh)
4. 官方格式列出姓名与邮箱联合作为旧键且匹配忽略大小写；官方 check-mailmap 说明指定文件会叠加到已有配置。这使“直接在被审仓库对两个文件分别执行”不成立。设计隔离配置和工作目录，只读取源仓库的原始作者字段。[gitmailmap](https://git-scm.com/docs/gitmailmap) · [check-mailmap](https://git-scm.com/docs/git-check-mailmap)
5. shortlog 说明 release 公告是作者分组的直接用途。抽取作者，包含范围内的合并提交，每个 commit 一票；不包括合著 trailer 和 committer。[git shortlog](https://git-scm.com/docs/git-shortlog)

验证草案：建立无网络的真实临时仓库，使用固定日期和示例作者。对一对一变更、2→1、1→2、保留不动、混合转移分别检查源/目标计数和 Git 可定位的见证。覆盖空范围、无效 revision、文件缺失后恢复、仓库自带映射/全局配置、姓名大小写，另以独立 git shortlog -se 检查侧边统计。预研没有写产品源码。
