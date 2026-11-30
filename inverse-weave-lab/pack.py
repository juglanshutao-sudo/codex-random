"""Build the self-contained offline edition alongside the editable source."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def standalone():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    scripts = []

    def inline_style(match):
        css = (ROOT / match[1]).read_text(encoding="utf-8")
        return f"<style>\n{css}\n</style>"

    def collect_script(match):
        code = (ROOT / match[1]).read_text(encoding="utf-8")
        scripts.append(f"<script>\n{code}\n</script>")
        return ""

    html = re.sub(r'<link rel="stylesheet" href="([^"]+)">', inline_style, html)
    html = re.sub(r'<script defer src="([^"]+)"></script>', collect_script, html)
    return html.replace("</body>", "\n".join(scripts) + "\n</body>")


if __name__ == "__main__":
    (ROOT / "shuttle-loom.html").write_text(standalone(), encoding="utf-8")
