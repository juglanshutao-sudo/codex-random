"""Read saved AcroForm fields from FHWA Form 1624 (Rev 02-07)."""
import csv
from io import BytesIO, StringIO


def form_input(raw, columns):
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError as exc:
        raise ValueError('Reading a form PDF requires pypdf (see requirements-pdf.txt)') from exc
    try:
        fields = PdfReader(BytesIO(raw)).get_fields() or {}
    except (PyPdfError, OSError) as exc:
        raise ValueError(f'Unable to read fillable FHWA worksheet: {exc}') from exc

    def value(name):
        if name not in fields:
            raise ValueError(f'Expected FHWA 1624 (Rev 02-07) AcroForm field {name}')
        return str(fields[name].get('/V','')).strip()

    sample = value('ws.gen.sampleNo')
    if not sample:
        raise ValueError('FHWA worksheet needs a saved Sample No.')
    method, np_flag = value('method'), value('np')
    if method not in ('','/Off','/A') or np_flag not in ('','/Off','/NP'):
        raise ValueError('Only a multipoint Method A worksheet or a PL/NP-only record is supported')
    output = StringIO(newline='')
    writer = csv.writer(output)
    writer.writerow(columns)
    mapped = []
    for which,kind,container in [('liquid','LL','cn'),('plastic','PL','nb')]:
        for i in (1,2,3):
            prefix = f'ws.{which}.'
            mapping = {k:f'{prefix}{name}{i}' for k,name in [
                ('tin',container),('tare_g','D'),('wet_g','A'),('dry_g','B')]}
            if kind=='LL':
                mapping['blows'] = f'{prefix}nb{i}'
            values = {k:value(v) for k,v in mapping.items()}
            if not any(values.values()):
                continue
            if kind=='LL' and method!='/A':
                raise ValueError('Select Method A on the liquid-limit worksheet before saving it')
            writer.writerow([sample,kind,values['tin'],values.get('blows',''),values['tare_g'],
                             values['wet_g'],values['dry_g'],f'Form 1624 {which} determination {i}'])
            mapped.append({'normalized_csv_line':len(mapped)+2,'fields':mapping})
    if np_flag == '/NP':
        writer.writerow([sample,'NP','','','','','','FHWA Form 1624: NP checkbox selected'])
        mapped.append({'normalized_csv_line':len(mapped)+2,'fields':{'note':'np'}})
    if not mapped:
        raise ValueError('Saved worksheet contains no raw determinations or NP mark')
    return output.getvalue(),dict(
        edition='FHWA 1624 Rev 02-07',sample=sample,method=method,np=np_flag,
        recorded_final_fields={k:value(k) for k in ('ws.liquid.LL','ws.liquid.LL2','ws.plastic.PL','ws.plastic.PI')},
        trials=mapped)
