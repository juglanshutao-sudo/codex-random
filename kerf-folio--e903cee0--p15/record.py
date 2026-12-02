"""A local workshop record. All geometry is stored in millimetres."""
import hashlib
import json
import math
from numbers import Real
from statistics import median

FACTORS = {"mm": 1, "in": 25.4}
FITS = ("blocked", "tight", "snug", "slip", "loose")
SCHEMA = "kerf-folio/1"


def finite(x):
    if isinstance(x, bool) or not isinstance(x, Real) or not math.isfinite(x):
        raise ValueError("expected a finite dimension")
    return float(x)


def q(x):
    return round(finite(x), 6)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def wording(value):
    require(isinstance(value, str) and bool(value.strip()), "machine, material and provenance require text")
    return value.strip()


def slot_series(r):
    return [q(r["stock_mm"] - r["kerf_mm"] + (i - r["count"] // 2) * r["step_mm"])
            for i in range(r["count"])]


def lot_id(r):
    keys = ("machine", "material", "stock_mm", "kerf_mm", "step_mm", "count", "source", "unit")
    canonical = json.dumps([r[k] for k in keys], ensure_ascii=False).encode()
    return hashlib.sha256(canonical).hexdigest()[:8].upper()


def check_observation(r, o):
    require(isinstance(o["slot"], int) and not isinstance(o["slot"], bool) and
            1 <= o["slot"] <= r["count"], "slot number outside the coupon")
    require(o["fit"] in FITS, "unknown fit")
    wording(o["source"])
    if o["opening_mm"] is not None:
        k = q(finite(o["opening_mm"]) - slot_series(r)[o["slot"] - 1])
        require(0 <= k < r["stock_mm"], "measured opening implies an invalid full kerf")


def observation(r, number):
    require(isinstance(number, int) and not isinstance(number, bool) and
            1 <= number <= len(r["observations"]), "unknown observation number")
    return r["observations"][number - 1]


def selection(r, number, kerf_observations=None):
    o = observation(r, number)
    require(o["fit"] != "blocked", "select an observation that accepted the stock")
    slots = slot_series(r)
    path = slots[o["slot"] - 1]
    result = {"observation": number}
    if kerf_observations is None:
        kerf = r["kerf_mm"] if o["opening_mm"] is None else q(o["opening_mm"] - path)
        origin = "initial kerf estimate" if o["opening_mm"] is None else f"measured opening, observation {number}"
    else:
        require(isinstance(kerf_observations,list) and len(kerf_observations)>0, "supply measurement IDs")
        samples = []
        for obs_id in kerf_observations:
            m = observation(r, obs_id)
            require(m["opening_mm"] is not None, f"observation {obs_id} has no measured opening")
            samples.append(q(m["opening_mm"] - slots[m["slot"]-1]))
        require(len(set(kerf_observations)) == len(samples), "repeat trials need distinct observation IDs")
        kerf = q(median(samples))
        origin = "median full kerf from recorded openings"
        result.update(kerf_observations=kerf_observations, kerf_range_mm=[min(samples),max(samples)])
    result.update(kerf_source=origin, full_kerf_mm=kerf,
                  finished_clearance_mm=q(path+kerf-r["stock_mm"]), stock_slot_path_mm=path)
    return result


def checked_beam(r):
    chosen = r["selection"]
    if chosen is None:
        return r["kerf_mm"]
    if "kerf_range_mm" in chosen:
        return chosen["kerf_range_mm"][1]
    return chosen["full_kerf_mm"]


def validate(r):
    require(isinstance(r, dict) and r["schema"] == SCHEMA, "unknown record format")
    require(r["unit"] in FACTORS, "record unit must be mm or in")
    for key in ("machine", "material", "source"):
        wording(r[key])
    stock, kerf, step = map(finite, (r["stock_mm"], r["kerf_mm"], r["step_mm"]))
    require(0.2 <= stock <= 30, "supported stock thickness is 0.2 to 30 mm")
    require(0 <= kerf < stock, "full kerf must be nonnegative and smaller than the stock")
    require(step >= .001, "slot spacing increment must be at least .001 mm")
    require(isinstance(r["count"], int) and 3 <= r["count"] <= 21 and r["count"] % 2 == 1,
            "use an odd coupon count from 3 to 21")
    widths = slot_series(r)
    require(.1 <= widths[0] and widths[-1] <= 40, "coupon slot paths must lie between 0.1 and 40 mm")
    require(isinstance(r["observations"], list), "invalid observation list")
    for observation in r["observations"]:
        check_observation(r, observation)
    if r["selection"] is not None:
        require(r["selection"] == selection(r, r["selection"]["observation"], r["selection"].get("kerf_observations")), "inconsistent saved compensation")
    return r


def new(args):
    scale = FACTORS[args.unit]
    return validate(dict(schema=SCHEMA, unit=args.unit, machine=wording(args.machine), material=wording(args.material),
                         source=wording(args.source), stock_mm=q(args.stock * scale), kerf_mm=q(args.kerf * scale),
                         step_mm=q(args.step * scale), count=args.count, observations=[], selection=None))


def pair_widths(r, width):
    selected = r["selection"]
    require(selected is not None, "log and select a fit before exporting a pair")
    require(.2 <= finite(width) <= 100, "supported finished tab width is 0.2 to 100 mm")
    k = selected["full_kerf_mm"]
    slot = q(width + selected["finished_clearance_mm"] - k)
    tab = q(width + k)
    require(slot >= .1, "selected fit gives a slot narrower than 0.1 mm")
    return slot, tab
