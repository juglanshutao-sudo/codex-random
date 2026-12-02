"""Create original, reproducible ODF 1.3 fixtures (no external template)."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

NS = "urn:oasis:names:tc:opendocument:xmlns:"
MIME = "application/vnd.oasis.opendocument.text"
XMLNS = " ".join(f'xmlns:{n}="{NS}{v}:1.0"' for n, v in {
    "office": "office", "style": "style", "text": "text",
    "fo": "xsl-fo-compatible", "manifest": "manifest"}.items())


def package(path, styles, content):
    manifest = f'''<manifest:manifest {XMLNS} manifest:version="1.3">
    <manifest:file-entry manifest:full-path="/" manifest:version="1.3" manifest:media-type="{MIME}"/>
    <manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>
    <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
    </manifest:manifest>'''
    with ZipFile(path, "w") as out:
        for name, data in [("mimetype", MIME), ("styles.xml", styles),
                           ("content.xml", content), ("META-INF/manifest.xml", manifest)]:
            info = ZipInfo(name)
            info.compress_type = ZIP_STORED if name == "mimetype" else ZIP_DEFLATED
            out.writestr(info, data.encode())


def make(path, revised=False):
    indent = "" if revised else 'fo:margin-left="0.8cm"'
    color = "#24485b" if revised else "#343434"
    styles = f'''<office:document-styles {XMLNS} office:version="1.3"><office:styles>
      <style:default-style style:family="paragraph">
        <style:paragraph-properties fo:margin-left="0cm" fo:line-height="120%"/>
        <style:text-properties fo:color="#222222" fo:font-size="10pt"/>
      </style:default-style>
      <style:style style:name="Body" style:family="paragraph"><style:paragraph-properties fo:margin-left="0.3cm"/><style:text-properties fo:font-size="11pt" fo:color="{color}"/></style:style>
      <style:style style:name="Field" style:display-name="观察记录" style:family="paragraph" style:parent-style-name="Body"><style:paragraph-properties fo:margin-left="0.8cm" fo:margin-top="0.2cm"/></style:style>
      <style:style style:name="ReportTitle" style:family="paragraph"><style:text-properties fo:font-size="18pt" fo:font-weight="bold"/></style:style>
      </office:styles></office:document-styles>'''
    content = f'''<office:document-content {XMLNS} office:version="1.3"><office:automatic-styles>
      <style:style style:name="P1" style:family="paragraph" style:parent-style-name="Field">
        <style:paragraph-properties {indent} fo:margin-bottom="0.15cm"/>
      </style:style></office:automatic-styles><office:body><office:text>
      <text:h text:outline-level="1" text:style-name="ReportTitle">潮线复测手记</text:h>
      <text:p text:style-name="P1" xml:id="field-note">东堤刻度线<text:s/>在退潮后露出。</text:p>
      <text:p text:style-name="Field">同一把尺用于次日复测。</text:p>
      <text:p>附记由巡测组整理。</text:p>
      </office:text></office:body></office:document-content>'''
    package(path, styles, content)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1] / "examples"
    make(root / "field-before.odt")
    make(root / "field-after.odt", revised=True)
