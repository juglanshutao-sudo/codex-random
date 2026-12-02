"""Filter annotation appearances for physical output before PyMuPDF flattens them."""
from pymupdf import mupdf as m


# ISO 32000-1, Table 165. Invisible is conditional for unrecognized types;
# Hidden suppresses print for every type; NoView only disables screen display.
INVISIBLE, HIDDEN, PRINT, NO_VIEW = 1, 2, 4, 32
SUPPORTED = {'FreeText', 'Square', 'Circle', 'Line', 'Polygon', 'PolyLine',
             'Highlight', 'Underline', 'Squiggly', 'StrikeOut', 'Caret', 'Ink',
             'Stamp', 'Widget'}
OTHER_STANDARD = {'Text','Link','Redact','Popup','FileAttachment','Sound','Movie',
                  'Screen','PrinterMark','TrapNet','Watermark','3D','RichMedia',
                  'Projection'}
OUTCOMES = ('printed','hidden','no_print','unknown_invisible')


def normal_appearance(obj):
    normal = m.pdf_dict_gets(m.pdf_dict_gets(obj,'AP'), 'N')
    if m.pdf_is_stream(normal):
        return True
    state = m.pdf_dict_gets(obj,'AS')
    return (m.pdf_is_dict(normal) and m.pdf_is_name(state)
            and m.pdf_is_stream(m.pdf_dict_get(normal, state)))


def prepare_print_objects(document):
    """Change the in-memory document only. Preserve ordering of printable marks."""
    catalog = document.pdf_catalog()
    if document.xref_get_key(catalog,'OCProperties')[0] != 'null':
        raise ValueError('原稿含可选内容图层，印刷与屏幕状态可能不同；请先导出平面印刷 PDF')
    if document.xref_get_key(catalog,'AcroForm/XFA')[0] != 'null':
        raise ValueError('原稿含 XFA 动态表单，请先导出带固定外观的印刷 PDF')
    need_appearances = document.xref_get_key(catalog,'AcroForm/NeedAppearances') == ('bool','true')
    doc = m.pdf_document_from_fz_document(document.this)
    counts = {}
    for index in range(len(document)):
        page = m.pdf_lookup_page_obj(doc,index)
        objects = m.pdf_dict_gets(page,'Annots')
        if m.pdf_is_null(objects):
            continue
        if not m.pdf_is_array(objects):
            raise ValueError(f'第 {index+1} 页批注列表无效')
        for position in reversed(range(m.pdf_array_len(objects))):
            obj = m.pdf_array_get(objects,position)
            kind = m.pdf_to_name(m.pdf_dict_gets(obj,'Subtype'))
            raw_flags = m.pdf_dict_gets(obj,'F')
            where = f'第 {index+1} 页第 {position+1} 个对象（{kind or "缺少类型"}）'
            if not kind or not (m.pdf_is_null(raw_flags) or m.pdf_is_int(raw_flags)):
                raise ValueError(f'{where} 的类型或印刷标记无效')
            flags = m.pdf_to_int(raw_flags)
            if flags & HIDDEN:
                outcome = 'hidden'
            elif not flags & PRINT:
                outcome = 'no_print'
            elif flags & INVISIBLE and kind not in SUPPORTED | OTHER_STANDARD:
                outcome = 'unknown_invisible'
            else:
                if kind not in SUPPORTED or not normal_appearance(obj):
                    raise ValueError(f'{where} 缺少受支持的固定印刷外观，请先导出平面印刷 PDF')
                if not m.pdf_is_null(m.pdf_dict_gets(obj,'OC')):
                    raise ValueError(f'{where} 依赖可选内容图层，请先导出平面印刷 PDF')
                if kind == 'Widget' and need_appearances:
                    raise ValueError(f'{where} 需要重建表单外观，请先导出平面印刷 PDF')
                outcome = 'printed'
            counts.setdefault(kind,dict.fromkeys(OUTCOMES,0))[outcome] += 1
            if outcome == 'printed':
                # Feed printable instances to the flattener as normal appearances,
                # including those specifically intended for paper only.
                m.pdf_dict_puts(obj,'F',m.pdf_new_int(flags & ~(NO_VIEW | INVISIBLE)))
            else:
                m.pdf_array_delete(objects,position)
    return counts


def print_summary(counts):
    if not isinstance(counts,dict) or not all(
        isinstance(row,dict) and set(row) == set(OUTCOMES)
        and all(type(n) is int and n >= 0 for n in row.values())
        for row in counts.values()
    ):
        raise ValueError('批注印刷审查计数无效')
    totals = {key:sum(row[key] for row in counts.values()) for key in OUTCOMES}
    return (f"批注及表单印出 {totals['printed']} 个；排除隐藏 {totals['hidden']} 个、"
            f"未设打印 {totals['no_print']} 个、不可识别且标记不可见 {totals['unknown_invisible']} 个。")
