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
