"""Build the offline edition. Requires only Python's standard library."""
import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def build():
    font = base64.b64encode((ROOT / "assets/instrument-serif-italic.ttf").read_bytes()).decode("ascii")
    css = f"""/* {read('LICENSE')} */
/* {read('assets/Instrument-Serif-LICENSE.txt')} */
@font-face {{
  font-family: 'Instrument Serif';
  font-style: italic;
  font-weight: 400;
  font-display: swap;
  src: url(data:font/ttf;base64,{font}) format('truetype');
}}
{read('src/style.css')}"""
    scripts = []
    for filename in ("engine.js", "session.js", "notebook-store.js", "wood.js", "chart.js", "src/lab.js"):
        code = read(filename)
        assert "</script" not in code.lower(), filename
        scripts.append(f"<script>\n{code}\n</script>")
    page = read("src/page.html")
    assert page.count("<!--STYLE-->") == page.count("<!--SCRIPTS-->") == 1
    return page.replace("<!--STYLE-->", "<style>\n" + css + "</style>").replace("<!--SCRIPTS-->", "\n".join(scripts))


if __name__ == "__main__":
    (ROOT / "index.html").write_text(build(), encoding="utf-8")
