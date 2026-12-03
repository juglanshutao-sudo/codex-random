"""Experiment: public prefix is insufficient to determine liability."""
entries = {'GHOST', 'GLOVE'}
for fragment, sealed, challenged in [('GH', 'GHOST', True), ('GH', '', True),
                                     ('GX', '', False), ('GHOST', '', False)]:
    if fragment in entries:
        ruling = 'last writer loses: terminal word'
    elif challenged:
        supported = sealed in entries and sealed.startswith(fragment) and len(sealed) > len(fragment)
        ruling = 'challenger loses: proof' if supported else 'last writer loses: no proof'
    else:
        ruling = 'continue'
    print(f'{fragment:5}  {sealed or "∅":5}  challenge={challenged!s:5}  {ruling}')
