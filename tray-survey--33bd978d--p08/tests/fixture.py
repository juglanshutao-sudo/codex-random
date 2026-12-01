"""Create compact OPC archives with deterministic bytes."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
START = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
PART = "Models/assembly.model"
MESH = """<mesh><vertices>
<vertex x="0" y="0" z="0"/><vertex x="2" y="0" z="0"/>
<vertex x="0" y="1" z="0"/><vertex x="0" y="0" z="1"/>
</vertices><triangles>
<triangle v1="0" v2="2" v3="1"/><triangle v1="0" v2="1" v3="3"/>
<triangle v1="0" v2="3" v3="2"/><triangle v1="1" v2="2" v3="3"/>
</triangles></mesh>"""
NESTED = f"""<model xmlns="{CORE}" unit="centimeter" xml:lang="en">
<resources><object id="1" name="wedge">{MESH}</object>
<object id="2"><components><component objectid="1" transform="1 1 0 -1 1 0 0 0 2 3 0 0"/></components></object>
<object id="3"><components><component objectid="2"/></components></object></resources>
<build><item objectid="3" transform="0 1 0 -1 0 0 0 0 1 1 2 0"/></build></model>"""

def package(path, model, rootpart=PART):
    rels = f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="{START}" Target="/{rootpart}"/></Relationships>'
    types = '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
    with ZipFile(path, 'w') as z:
        for key, data in [('_rels/.rels', rels), ('[Content_Types].xml', types), (rootpart, model)]:
            z.writestr(ZipInfo(key, (2020,1,1,0,0,0)), data, compress_type=ZIP_DEFLATED)

if __name__ == "__main__":
    package(Path(__file__).resolve().parents[1] / "samples" / "nested-wedge.3mf", NESTED)
