"""Build the batch's offline exhibition from its own project records."""
import html
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
BATCH = HERE.parent
ROOT = BATCH.parents[2]
GROUPS = {"A": "交互艺术", "B": "策略游戏", "C": "专业工作流", "D": "创作工具",
          "F": "可复现实验", "G": "基础系统"}
VIEW = ["B", "A", "D", "C", "F", "G"]
def esc(value):
    return html.escape(str(value), quote=True)

def link(href, label):
    return f'<a href="{esc(href)}">{esc(label)}</a>'

def render():
    projects = []
    for meta in sorted(ROOT.glob("*--7ab368--p*/project.json")):
        row = json.loads(meta.read_text())
        if row["batch_id"] != BATCH.name:
            raise ValueError(meta)
        projects.append((meta.parent, row))
    sections, nav = [], []
    for kind in VIEW:
        group = sorted(((p, r) for p, r in projects if r["category"] == kind),
                       key=lambda pair: pair[1]["project_id"])
        if not group:
            continue
        name = GROUPS[kind]
        nav.append(link("#group-"+kind, f"{name} · {len(group)}"))
        articles = []
        for directory, row in group:
            home = "../../../../"+quote(directory.name)+"/"
            slot = row["project_id"].rsplit("-", 1)[1]
            launch = []
            web = directory / "index.html"
            if web.exists():
                launch.append(link(home+"index.html", "进入作品"))
            demo = row.get("demo")
            if isinstance(demo, str) and (directory/demo).is_file() and demo != "index.html":
                launch.append(link(home+quote(demo), "演示材料"))
            if (directory/"README.md").is_file():
                launch.append(link(home+"README.md", "源码与运行说明"))
            reports = sorted((BATCH/"reviews"/slot).glob("*/V[3-9].md"), key=lambda f: (f.parent.name, f.name))
            for role, label in (("theory","理论复验"),("method","方法复验"),("replica","独立复现"),("workflow","工作流复验"),("source","核心复验"),("visual","体验复验")):
                matches = [f for f in reports if f.parent.name == role]
                if matches:
                    launch.append(link("../"+quote(matches[-1].relative_to(BATCH).as_posix()), label))
            image_path = row.get("exhibit_image")
            figure = ""
            if image_path and (directory/image_path).is_file():
                figure = f'<a class="sample" href="{home+quote(image_path)}"><img loading="lazy" alt="{esc(row["title"])}的运行或实验图" src="{home+quote(image_path)}"></a>'
            command = row.get("run")
            invocation = f'<code>{esc(command)}</code>' if isinstance(command, str) else ""
            result = row.get("verified_result")
            outcome = f'<p class="result">{esc(result)}</p>' if result else ""
            articles.append(f'<article>{figure}<div><small>{esc(slot)} · {esc(row["status"])}</small><h3>{esc(row["title"])}</h3><p>{esc(row["core_mechanism"])}</p>{outcome}{invocation}<footer>{" ".join(launch)}</footer></div></article>')
        sections.append(f'<section id="group-{kind}"><h2>{name}</h2>{"".join(articles)}</section>')
    template = (HERE/"template.html").read_text()
    return template.replace("{{NAV}}"," ".join(nav)).replace("{{PROJECTS}}","\n".join(sections))

if __name__ == "__main__":
    (HERE/"index.html").write_text(render())
