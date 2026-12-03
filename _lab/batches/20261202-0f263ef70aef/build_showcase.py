"""Render this batch's portable exhibit from its registered scope and project metadata."""
import html
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
SCOPE = json.loads((HERE / "candidates.json").read_text())["selected"]
LABELS = dict(A="视觉作品", B="游戏", C="实用软件", D="创作工具", F="工程与科研", G="基础系统")
GITHUB = f"https://github.com/juglanshutao-sudo/codex-random/tree/main/"
esc = html.escape


def project_entry(plan):
    directory = ROOT / plan["directory"]
    path = directory / "project.json"
    if not path.is_file():
        return ""
    meta = json.loads(path.read_text())
    prefix = "../../../" + quote(plan["directory"]) + "/"
    demo = meta.get("demo", "")
    extra = []
    if isinstance(demo, str) and demo and (directory / demo).is_file():
        label = "查看演示"
        if demo.lower().endswith(".html"):
            label = "打开作品"
        extra.append((prefix + quote(demo), label))
    if (directory / "index.html").is_file() and demo != "index.html":
        extra.insert(0, (prefix + "index.html", "打开作品"))
    samples = {
        "P02": [("evidence/listening/fixed.wav", "听固定调律"),
                ("evidence/listening/adaptive.wav", "听动态调律")],
        "P05": [("demo/zenodo/advanced-recovery.zip", "下载实录恢复包")],
        "P10": [("evidence/v3/two-windows.svg", "打开可续编印样")],
    }
    for relative, caption in samples.get(plan["slot"], []):
        if (directory / relative).is_file():
            extra.append((prefix + quote(relative), caption))
    if plan["slot"] == "P11":
        extra.extend([("print/letterbox.pdf", "印盘 I · 投信"),
                      ("print/dead-letter.pdf", "印盘 II · 分拣"),
                      ("print/window-closed.pdf", "印盘 III · 无人窗口")])
    external = GITHUB + quote(plan["directory"])
    extra += [(external + "/README.md", "运行与源码"), (external + "/reviews", "独立审查")]
    links = " ".join(f'<a href="{esc(url)}">{esc(label)}</a>' for url, label in extra)
    stills = {"P09": "evidence/v3/desktop-release.png", "P10": "evidence/v3/desktop-read.png",
              "P11": "evidence/v3/desktop.png", "P12": "evidence/v3-desktop.png"}
    still = stills.get(plan["slot"])
    if plan["slot"] == "P07":
        still = "demo/scan-design/residuals.svg"
    if not still and isinstance(demo, str) and demo.lower().endswith((".png", ".svg", ".jpg", ".webp")):
        still = demo
    preview = ""
    if still and (directory / still).is_file():
        subject = "运行截图" if plan["slot"] in stills else "结果图"
        src = esc(prefix + quote(still))
        preview = (f'<details><summary>{subject}</summary><a href="{src}">'
                   f'<img loading="lazy" src="{src}" alt="{esc(plan["title"])}的{subject}"></a></details>')
    title = meta.get("title") or meta.get("name") or plan["title"]
    summary = meta.get("summary") or plan["action"]
    return f'''<article data-category="{esc(plan['category'])}"><div class="slot">{esc(plan['slot'])}<span>{esc(LABELS[plan['category']])}</span></div><div class="copy"><h2>{esc(title)}</h2><p>{esc(summary)}</p><div class="links">{links}</div>{preview}</div><div class="run"><span>{esc(meta['status'])}</span><code>{esc(str(meta['run']))}</code></div></article>'''


def main():
    rendered = [(plan, project_entry(plan)) for plan in SCOPE]
    cats = dict.fromkeys(plan["category"] for plan, entry in rendered if entry)
    filters = "".join(f'<button type="button" data-filter="{k}" aria-pressed="false">{v}</button>'
                      for k, v in LABELS.items() if k in cats)
    body = "\n".join(entry for _, entry in rendered)
    template = (HERE / "showcase.template").read_text()
    result = template.replace("@@BATCH@@", esc(BATCH)).replace("@@ENTRIES@@", body).replace("@@FILTERS@@", filters)
    (HERE / "index.html").write_text(result)


if __name__ == "__main__":
    main()
