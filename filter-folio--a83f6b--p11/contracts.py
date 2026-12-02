"""The project schema and grayscale file contract used by both public commands."""
import math

LIMIT = 4_194_304


def validate_png(path, image, mode):
    # Pillow expands packed grayscale samples into L. Read IHDR to distinguish
    # the on-disk contract from the decoded array representation.
    with path.open('rb') as stream:
        header = stream.read(26)
    expected_color = {'L': 0, 'RGB': 2}[mode]
    if (len(header) < 26 or header[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
            or header[24:26] != bytes([8,expected_color]) or image.mode != mode
            or getattr(image, 'n_frames', 1) != 1 or 'transparency' in image.info
            or 'icc_profile' in image.info):
        raise ValueError(f'{path}: expected one opaque, 8-bit {mode} PNG without ICC')
    if image.width*image.height > LIMIT:
        raise ValueError(f'{path}: input exceeds {LIMIT} pixels')


def validate_settings(settings):
    if not isinstance(settings,dict) or type(settings.get('version')) is not int or settings['version']!=1:
        raise ValueError('folio.json: expected version 1')
    matrix=settings.get('matrix')
    if not isinstance(matrix,list) or len(matrix)!=2:
        raise ValueError('matrix: expected two filter rows')
    for i,row in enumerate(matrix):
        if not isinstance(row,list) or len(row)!=3:
            raise ValueError(f'matrix[{i}]: expected three RGB responses')
        for j,v in enumerate(row):
            if type(v) not in (int,float) or not (0<=v<=1) or not math.isfinite(v):
                raise ValueError(f'matrix[{i}][{j}]: expected a finite JSON number within 0..1')
        if not math.isclose(sum(row),1,abs_tol=1e-9,rel_tol=0):
            raise ValueError(f'matrix[{i}]: normalize the row to sum to 1')
    for key in ('rgb_low','rgb_high'):
        bound=settings.get(key)
        if not isinstance(bound,list) or len(bound)!=3 or any(type(v) is not int or not 0<=v<=255 for v in bound):
            raise ValueError(f'{key}: expected three integer RGB bytes')
    if any(l>h for l,h in zip(settings['rgb_low'],settings['rgb_high'])):
        raise ValueError('rgb_low must not exceed rgb_high')
    if not isinstance(settings.get('profile_source'),str) or not settings['profile_source'].strip():
        raise ValueError('profile_source: describe the origin of the filter coefficients')
