"""从本批项目记录生成可检索、可复验的 GitHub 交付页。"""
import argparse
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
CATEGORIES = dict(A='视觉与交互', B='游戏', C='实用软件', D='创作工具',
                  E='AI 工作流', F='工程与科研', G='基础系统')


def relative_link(directory, file, label):
    target = (directory / file).resolve()
    if not target.is_file():
        raise ValueError(f'文件未找到 {target}')
    return f'[{label}](../../../{target.relative_to(ROOT).as_posix()})'


def render():
    selected = json.loads((BATCH / 'selection.json').read_text())
    if [s['slot'] for s in selected] != [f'P{i:02}' for i in range(1, 17)]:
        raise ValueError('预期 16 个不同槽位')
    table, ready, exploration, demand = [], [], [], []
    for s in selected:
        slot = s['slot']
        project = ROOT / s['path']
        meta = project / 'project.json'
        record = json.loads(meta.read_text()) if meta.exists() else {}
        links = []
        if (project / 'README.md').is_file():
            links.append(relative_link(project, 'README.md', '运行'))
        for key, label in [('demo','体验'), ('review','评审')]:
            if isinstance(record.get(key), str) and record[key]:
                links.append(relative_link(project, record[key], label))
        if record.get('release_ready'):
            if record.get('slot') != slot or record.get('batch_id') != BATCH.name:
                raise ValueError(f'{slot} 批次或归属不匹配')
            if not record.get('verified_commit') or len(set(record['reviewers'])) < (3 if record.get('exploratory') else 1):
                raise ValueError(f'{slot} 需要版本绑定与独立评审')
            if record['owner'] in record['reviewers'] or len(links) != 3:
                raise ValueError(f'{slot} 评审独立性或交付入口不完整')
            ready.append(slot)
            if record.get('exploratory'):
                exploration.append(slot)
            if record.get('demand_evidence'):
                demand.append(slot)
        title = record.get('title') or s['name']
        status = record.get('status', '已登记')
        outcome = record.get('verified_result') or s['mechanism']
        table.append(f'| {slot} | {title} | {CATEGORIES[s["category"]]} | {outcome} | {status} | {" · ".join(links)} |')
    lines = [f'# 自主研发实验室 · {BATCH.name}', '',
             f'通过研发及独立复验 **{len(ready)}/16** 项，其中探索研究 **{len(exploration)}** 项，有需求证据的项目 **{len(demand)}** 项。远端接纳情况另见保存回执。', '',
             '| 槽位 | 项目 | 类别 | 机制与验证结果 | 研发状态 | 入口 |',
             '|---|---|---|---|---|---|', *table, '',
             '## 选题、工作分工与保存', '',
             '主智能体核对了 63 个历史项目。共同登记分支接纳本批序号 626–641。16 名负责人在互不重叠的目录实施，实际并发上限为一名主智能体和六名子智能体。四项研究的文献、方法与复现分别由三个独立任务负责。各项目评审页列有角色、问题、实测和对应提交。', '',
             '[登记回执](registration.json) · [环境与分工](environment.md) · [备选与避重](alternatives.md) · [全部选题](selection.json) · [仓库总索引](../../catalog/README.md)', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path = BATCH / 'report.md'
    result = render()
    if args.check:
        if not path.exists() or path.read_text() != result:
            raise SystemExit('批次报告与项目元数据不一致')
    else:
        path.write_text(result)
