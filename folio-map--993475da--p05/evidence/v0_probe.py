import io, hashlib, pypdf, fitz
from pypdf import PdfWriter, PdfReader
from pypdf.generic import DictionaryObject as D, NumberObject as N, NameObject as K, ArrayObject as A, TextStringObject as T
src=io.BytesIO()
w=PdfWriter()
for _ in range(4):w.add_blank_page(120,100)
w.write(src)
data=src.getvalue()
w=PdfWriter(io.BytesIO(data),incremental=True)
w.root_object[K('/PageLabels')]=D({K('/Nums'):A([N(0),D({K('/P'):T('封面')}),N(1),D({K('/S'):K('/A'),K('/St'):N(26)})])})
out=io.BytesIO()
w.write(out)
result=out.getvalue()
assert result.startswith(data)
print('pypdf',pypdf.__version__,'PyMuPDF',fitz.VersionBind)
print('incremental_prefix_equal',result.startswith(data),'old/new',len(data),len(result))
print('pypdf',PdfReader(io.BytesIO(result)).page_labels)
doc=fitz.open(stream=result,filetype='pdf'); print('MuPDF',[p.get_label() for p in doc])
