"""Closed-form double rounding predictions for positive inputs in [1, 2)."""


def midpoint_geometry(grid_bits, q, p):
    """One misleading side per target midpoint, measured in source ticks."""
    spacing = 1 << (grid_bits - q + 1)
    one_extra = q == p + 1
    # At exactly half a q-step the midpoint wins only if its q-index is even.
    widths = {"nearest": max(0, spacing // 2 - int(one_extra)),
              "odd": spacing - 1 if one_extra else 0}
    return {"midpoints": 1 << (p - 1), "intermediate_step_ticks": spacing,
            "width_per_midpoint": widths}


def signed_interval(cell, midpoint, radius):
    """Inclusive endpoints of the failing side; cell counts upward from 1."""
    if not radius:
        return None
    if cell % 2:
        return midpoint - radius, midpoint - 1, 1
    return midpoint + 1, midpoint + radius, -1


def analytic_runs(grid_bits, q, p, mode):
    """Stream intervals by target cell without visiting source ticks."""
    geometry = midpoint_geometry(grid_bits, q, p)
    radius = geometry["width_per_midpoint"][mode]
    if not radius:
        return
    step = 1 << (grid_bits - p + 1)
    first_midpoint = (1 << grid_bits) + step // 2
    for cell in range(geometry["midpoints"]):
        yield signed_interval(cell, first_midpoint + cell * step, radius)
