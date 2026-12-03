"""In-image axis references, with conservative scale-only error propagation."""
import math


def bounded_number(value, label, lower=0, inclusive=False):
    if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    if value < lower or (value == lower and not inclusive):
        raise ValueError(f"{label} is below the supported range")
    return float(value)


def axis_reference(entry, axis, size):
    if not isinstance(entry,dict):
        raise ValueError(f"missing {axis} axis reference")
    coordinates = []
    for name in ('start_px','end_px'):
        point = entry.get(name)
        if not isinstance(point,list) or len(point) != 2:
            raise ValueError(f"{axis}.{name} requires two pixel coordinates")
        xy = [bounded_number(n, f"{axis}.{name}", inclusive=True) for n in point]
        if any(v >= maximum for v,maximum in zip(xy,size)):
            raise ValueError(f"{axis}.{name} outside the original image")
        coordinates.append(xy)
    a,b=coordinates
    along=0 if axis=='x' else 1
    if a[1-along] != b[1-along]:
        raise ValueError(f"{axis} reference must be parallel to its scan axis")
    span=abs(b[along]-a[along])
    length=bounded_number(entry.get("length_mm"),f"{axis}.length_mm")
    error=bounded_number(entry.get("endpoint_error_px",0),f"{axis}.endpoint_error_px",inclusive=True)
    length_error=bounded_number(entry.get("length_error_mm",0),f"{axis}.length_error_mm",inclusive=True)
    if span <= max(2*error,1) or length <= length_error:
        raise ValueError(f"{axis} reference span is too short for its error bounds")
    scale=span/length
    if not 100 <= scale*25.4 <= 2400:
        raise ValueError(f"{axis} effective resolution outside 100 to 2400 dpi")
    return {"start_px":a,"end_px":b,"span_px":span,"length_mm":length,
            "endpoint_error_px":error,"length_error_mm":length_error,
            "px_per_mm":scale, "px_per_mm_range":[(span-2*error)/(length+length_error),
                                                  (span+2*error)/(length-length_error)]}


def reference_receipt(spec,size):
    if not isinstance(spec,dict) or not isinstance(spec.get('source'),str) or not spec['source'].strip():
        raise ValueError("reference requires a source description")
    if spec.get("size_px") != list(size):
        raise ValueError("reference size_px differs from input image dimensions")
    kind=spec.get('kind')
    if kind not in ('physical_marks','generated_marks','inherited_scale'):
        raise ValueError("reference kind must be physical_marks, generated_marks or inherited_scale")
    axes={axis:axis_reference(spec.get(axis),axis,size) for axis in ('x','y')}
    return {"method":"axis_references", "kind":kind,"source":spec['source'],"references":axes,
            "dpi_x":25.4*axes['x']['px_per_mm'],"dpi_y":25.4*axes['y']['px_per_mm'],
            "assumptions":["uniform scale along each image axis", "orthogonal image axes"],
            "scale_verification": {"physical_marks":"user-identified physical ruler lengths",
                                   "generated_marks":"known lengths in generated specimen",
                                   "inherited_scale":"source-scale assumption propagated through resampling"}[kind]}


def period_bounds(dx,dy,cal):
    """Gauge interval from declared reference limits alone."""
    scales=cal['references']
    return [20/math.hypot(dx/scales['x']['px_per_mm_range'][i],
                          dy/scales['y']['px_per_mm_range'][i]) for i in (0,1)]
