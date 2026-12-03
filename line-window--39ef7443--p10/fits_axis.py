"""Read the coordinate cards of a primary, separable FREQ or VRAD image axis."""
import hashlib
import re
from decimal import Decimal, InvalidOperation

SUPPORTED = ("FREQ", "VRAD")
PRIMARY_CARD = re.compile(
    r"(?:SIMPLE|GROUPS|NAXIS\d*|WCSAXES|CTYPE\d+|CUNIT\d+|CRPIX\d+|"
    r"CRVAL\d+|CDELT\d+|PC\d+_\d+|CD\d+_\d+|CROTA\d+|"
    r"PV\d+_\d+|PS\d+_\d+|RESTFRQ|RESTFREQ|SPECSYS)"
)


def header_cards(path):
    # The file extension explicitly distinguishes an ASCII header listing.
    is_listing = path.suffix.lower() == ".hdr"
    with path.open("rb") as file:
        if is_listing:
            raw = file.read(1024*1024+1)
            if len(raw) > 1024*1024:
                raise ValueError("FITS header listing exceeds 1 MiB")
            cards = raw.decode("ascii").splitlines()
        else:
            blocks, cards = [], []
            for _ in range(365):
                block = file.read(2880)
                if len(block) != 2880:
                    raise ValueError("incomplete FITS primary header block")
                blocks.append(block)
                lines = [block[i:i+80].decode("ascii") for i in range(0, 2880, 80)]
                cards.extend(lines)
                if any(line.rstrip() == "END" for line in lines):
                    break
            else:
                raise ValueError("missing END in first MiB of FITS header")
            raw = b"".join(blocks)
    if not cards or cards[0][:8].strip() != "SIMPLE":
        raise ValueError("expected primary SIMPLE FITS header (plain text requires .hdr)")
    fields = {}
    for card in cards:
        if card.rstrip() == "END":
            break
        key = card[:8].strip()
        if card[8:10] == "= " and re.fullmatch(
            r"(?:PC|CD)\d{6}|C[QP](?:DIS|ERR)\d+|D[QP]\d+|D2IM(?:DIS)?\d+|DET2IM\d+|DC-FLAG", key
        ):
            raise ValueError(f"unsupported distortion or legacy WCS {key}")
        if card[8:10] != "= " or not PRIMARY_CARD.fullmatch(key):
            continue
        if key in fields:
            raise ValueError(f"duplicate primary FITS keyword {key!r}")
        value = card[10:].lstrip()
        # Slash is legal inside a quoted unit such as 'm/s'.
        if value.startswith("'"):
            end = value.find("'", 1)
            if end < 0:
                raise ValueError(f"unterminated FITS string for {key}")
            fields[key] = value[1:end].strip()
        else:
            fields[key] = value.split("/", 1)[0].strip()
    if fields.get("SIMPLE") != "T" or fields.get("GROUPS", "F") != "F":
        raise ValueError("requires a SIMPLE primary image without random groups")
    return fields, hashlib.sha256(raw).hexdigest(), "header-listing" if is_listing else "primary-header-blocks"


def decimal_card(fields, key):
    try:
        value = Decimal(fields[key].replace("D","E"))
    except (KeyError, InvalidOperation) as exc:
        raise ValueError(f"missing or invalid numeric FITS card {key}") from exc
    if not value.is_finite() or (value and abs(value.adjusted()) > 100):
        raise ValueError(f"unsupported FITS number in {key}")
    return value


def integer_card(fields, key):
    value = decimal_card(fields, key)
    if value < 1 or value != value.to_integral_value():
        raise ValueError(f"{key} must be a positive FITS integer")
    return int(value)


def native_edges(settings, count):
    if "edge_indices" in settings:
        ids = settings["edge_indices"]
        if "channels" in settings:
            raise ValueError("choose either edge_indices or channels")
        if not isinstance(ids, list) or len(ids) < 2 or any(type(i) is not int or not 0 <= i <= count for i in ids):
            raise ValueError("edge_indices requires at least two zero-based native edges within NAXIS")
        direction = 1 if ids[-1] > ids[0] else -1
        if any((b-a)*direction <= 0 for a,b in zip(ids, ids[1:])):
            raise ValueError("edge_indices must be strictly monotonic")
        return ids
    limits = settings.get("channels", [1, count])
    if (not isinstance(limits,list) or len(limits) != 2
            or any(type(i) is not int or not 1 <= i <= count for i in limits)):
        raise ValueError("channels must be two inclusive one-based native channel numbers")
    first, last = limits
    if abs(last-first) >= 1_000_000:
        raise ValueError("select at most one million FITS channels per report")
    return (list(range(first-1,last+1)) if first <= last
            else list(range(first,last-2,-1)))


def load_axis(path, settings, c, units):
    unknown = settings.keys()-{"file","channels","edge_indices","source"}
    if unknown:
        raise ValueError("unknown fits settings: " + ", ".join(sorted(unknown)))
    fields, fingerprint, digest_scope = header_cards(path)
    dims = integer_card(fields, "NAXIS")
    if dims > 99 or ("WCSAXES" in fields and integer_card(fields, "WCSAXES") != dims):
        raise ValueError("unsupported FITS axis count or WCSAXES mismatch")
    spectral = [i for i in range(1,dims+1) if fields.get(f"CTYPE{i}") in SUPPORTED]
    if len(spectral) != 1:
        raise ValueError("requires exactly one primary linear FREQ or VRAD spectral axis")
    axis = spectral[0]
    k = str(axis)
    for name in fields:
        pc = re.fullmatch(r"PC(\d+)_(\d+)", name)
        if pc:
            i,j = map(int, pc.groups())
            if axis in (i,j) and decimal_card(fields, name) != int(i==j):
                raise ValueError(f"unsupported spectral PC matrix element {name}")
        if re.fullmatch(r"CD\d+_\d+", name) or (name.startswith("CROTA") and decimal_card(fields,name) != 0):
            raise ValueError(f"unsupported FITS matrix or rotation {name}")
        if re.fullmatch(r"P[VS]"+k+r"_\d+",name):
            raise ValueError(f"unsupported spectral WCS parameter {name}")
    count = integer_card(fields, "NAXIS"+k)
    ids = native_edges(settings, count)
    crpix, crval, step = (decimal_card(fields, prefix+k) for prefix in ("CRPIX", "CRVAL", "CDELT"))
    if step == 0:
        raise ValueError("zero CDELT spectral increment")
    rest = decimal_card(fields,"RESTFRQ" if "RESTFRQ" in fields else "RESTFREQ")
    if "RESTFRQ" in fields and "RESTFREQ" in fields and decimal_card(fields,"RESTFREQ") != rest:
        raise ValueError("conflicting FITS rest frequencies")
    if rest <= 0 or not fields.get("SPECSYS"):
        raise ValueError("positive rest frequency and explicit primary SPECSYS required")
    typ, unit = fields["CTYPE"+k], fields.get("CUNIT"+k)
    scale = units if typ == "FREQ" else {"m/s": Decimal(".001"), "km/s": 1}
    if unit not in scale:
        raise ValueError(f"missing or unsupported {typ} unit {unit!r}")
    edges = []
    for idx in ids:
        world = (crval+(Decimal(idx)+Decimal(".5")-crpix)*step)*scale[unit]
        edges.append(world if typ == "FREQ" else rest*(c-world)/c)
    provenance = dict(filename=path.name, header_sha256=fingerprint, digest_scope=digest_scope,
                      wcs="primary", spectral_axis=axis, native_channels=count,
                      ctype=typ, cunit=unit, crpix=crpix, crval=crval, cdelt=step)
    if "source" in settings:
        if not isinstance(settings["source"],str):
            raise ValueError("fits.source must be text")
        provenance["declared_source"] = settings["source"]
    return rest, fields["SPECSYS"], edges, provenance, ids
