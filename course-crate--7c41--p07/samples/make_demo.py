"""Build deterministic course ZIPs using the public template and an original dependency example."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

SAMPLES = Path(__file__).resolve().parent
CP2004 = "http://www.imsglobal.org/xsd/imscp_v1p1"
ADL2004 = "http://www.adlnet.org/xsd/adlcp_v1p3"

GRAPH = f'''<manifest xmlns="{CP2004}" xmlns:adlcp="{ADL2004}" identifier="museum" xml:base="course/">
 <metadata><schema>ADL SCORM</schema><schemaversion>2004 4th Edition</schemaversion></metadata>
 <organizations default="visitors"><organization identifier="visitors"><title>博物馆 · 参观路线</title>
  <item identifier="hall"><title>展厅</title>
   <item identifier="item-light" identifierref="light"><title>光与色</title></item>
   <item identifier="item-shadow" identifierref="shadow"><title>投影</title></item>
  </item></organization><organization identifier="guides"><title>讲解员</title>
  <item identifier="repeat" identifierref="light"><title>复习光与色</title></item>
  <item identifier="remote" identifierref="web"><title>博物馆在线入口</title></item></organization></organizations>
 <resources xml:base="modules/">
  <resource identifier="light" adlcp:scormType="sco" xml:base="light/" href="%E5%85%89.html?mode=1#red">
   <file href="光.html"/><dependency identifierref="common"/></resource>
  <resource identifier="shadow" adlcp:scormType="sco" xml:base="shadow/" href="start.html">
   <file href="start.html"/><dependency identifierref="common"/></resource>
  <resource identifier="common" adlcp:scormType="asset" xml:base="../media/">
   <file href="projection.txt"/><dependency identifierref="credit"/></resource>
  <resource identifier="credit" adlcp:scormType="asset" xml:base="../">
   <file xml:base="credits/" href="作者.txt"/></resource>
  <resource identifier="web" adlcp:scormType="asset" href="https://example.org/museum"/></resources></manifest>'''

def pack(path, files):
    with ZipFile(path, "w") as archive:
        for name, content in files.items():
            archive.writestr(ZipInfo(name, (2026, 1, 1, 0, 0, 0)), content, compress_type=ZIP_DEFLATED)

def main():
    pack(SAMPLES / "adapt-control.zip", {
        "imsmanifest.xml": (SAMPLES / "adapt-1.2-imsmanifest.xml").read_bytes(),
        "index_lms.html": "<!doctype html><title>Local fixture</title><p>Local route control.</p>"})
    entries = {"imsmanifest.xml": GRAPH, "course/modules/light/光.html": "<title>光与色</title>",
               "course/modules/shadow/start.html": "<title>投影</title>",
               "course/media/projection.txt": "Projection notes.", "course/credits/作者.txt": "原创示例"}
    pack(SAMPLES / "museum.zip", entries)
    del entries["course/credits/作者.txt"]
    pack(SAMPLES / "museum-missing.zip", entries)

if __name__ == "__main__":
    main()
