"""Original compact fixtures for whole-list inheritance and invalid references."""
from pathlib import Path
from make_examples import XMLNS, package

def make(root):
    base = '''<style:tab-stops>
    <style:tab-stop style:position="2cm" style:type="left"/>
    <style:tab-stop style:position="4cm" style:type="right" style:leader-style="dotted"/>
    </style:tab-stops>'''
    replace = '<style:tab-stops><style:tab-stop style:position="3cm" style:type="left"/></style:tab-stops>'
    styles = f'''<office:document-styles {XMLNS} office:version="1.3"><office:styles>
    <style:default-style style:family="paragraph"><style:paragraph-properties style:tab-stop-distance="1cm"/></style:default-style>
    <style:style style:name="Survey" style:family="paragraph"><style:paragraph-properties>{base}</style:paragraph-properties></style:style>
    <style:style style:name="Reading" style:family="paragraph" style:parent-style-name="Survey"/>
    </office:styles></office:document-styles>'''
    content = f'''<office:document-content {XMLNS} office:version="1.3"><office:automatic-styles>
    <style:style style:name="Stop3" style:family="paragraph" style:parent-style-name="Reading">
    <style:paragraph-properties>{replace}</style:paragraph-properties></style:style>
    <style:style style:name="Reset" style:family="paragraph" style:parent-style-name="Reading">
    <style:paragraph-properties><style:tab-stops/></style:paragraph-properties></style:style>
    <style:style style:name="NoOverride" style:family="paragraph" style:parent-style-name="Survey">
    <style:paragraph-properties fo:margin-top="0cm"/></style:style>
    </office:automatic-styles><office:body><office:text>
    <text:p text:style-name="Reading">A<text:tab/>INHERITED</text:p>
    <text:p text:style-name="Stop3">B<text:tab/>REPLACED</text:p>
    <text:p text:style-name="Reset">C<text:tab/>CLEARED</text:p>
    <text:p>D<text:tab/>DEFAULT</text:p>
    <text:p text:style-name="Survey">E<text:tab/>DIRECT</text:p>
    <text:p text:style-name="NoOverride">F<text:tab/>AUTOINHERIT</text:p>
    </office:text></office:body></office:document-content>'''
    package(root / "tab-stops.odt", styles, content)
    # The only definition of HeaderOnly is an automatic style from styles.xml.
    foreign = '<office:automatic-styles><style:style style:name="HeaderOnly" style:family="paragraph"><style:paragraph-properties fo:margin-left="9cm"/></style:style></office:automatic-styles>'
    package(root / "dangling-scope.odt", styles.replace("</office:document-styles>",
            foreign + "</office:document-styles>"), content.replace('text:style-name="Reading"', 'text:style-name="HeaderOnly"'))

if __name__ == "__main__":
    make(Path(__file__).resolve().parents[1] / "examples")
