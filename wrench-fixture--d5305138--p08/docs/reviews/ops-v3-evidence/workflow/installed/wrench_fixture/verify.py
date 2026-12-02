"""Solver-independent physical checks. Only standard-library scalar arithmetic."""
import math


def _finite(values):
    return all(isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v) for v in values)


def verify_allocation(design, wrench, allocations, enforce_caps=True):
    try:
        by_id = {row["id"]: row for row in allocations}
        if len(by_id) != len(allocations) or set(by_id) != {c.id for c in design.contacts}:
            return {"passed": False, "error": "contact IDs do not match design exactly"}
        if len(wrench) != 3 or not _finite(wrench):
            return {"passed": False, "error": "finite three-component external wrench required"}
        values = []
        for row in allocations:
            if len(row["force_n"]) != 2:
                return {"passed": False, "error": "two force components required"}
            values.extend(row["force_n"])
            if "edge_coefficients_n" in row:
                if len(row["edge_coefficients_n"]) != 2:
                    return {"passed": False, "error": "two edge coefficients required"}
                values.extend(row["edge_coefficients_n"])
        if not _finite(values):
            return {"passed": False, "error": "nonfinite/non-numeric allocation"}
        force_scale = max(1.0, *(abs(v) for v in wrench[:2]), *(abs(v) for row in allocations for v in row["force_n"]))
        force_tol = 1e-8 * force_scale
        sums = [[], [], []]
        checks = []
        for c in design.contacts:
            row = by_id[c.id]
            fx, fy = row["force_n"]
            nx, ny = c.normal
            normal, tangent = fx * nx + fy * ny, -fx * ny + fy * nx
            rx, ry = c.position[0] - design.reference_origin[0], c.position[1] - design.reference_origin[1]
            moment = rx * fy - ry * fx
            for column, value in zip(sums, [fx, fy, moment]):
                column.append(value)
            cone = max(0.0, -normal, abs(tangent) - c.mu * normal)
            cap = max(0.0, normal - c.normal_cap) if enforce_caps else 0.0
            disabled = math.hypot(fx, fy) if not c.available else 0.0
            edge_error = 0.0
            if "edge_coefficients_n" in row:
                lo, hi = row["edge_coefficients_n"]
                edge_error = max(0.0, -lo, -hi, abs(normal - lo - hi), abs(tangent - c.mu * (hi - lo)))
            checks.append({"id": c.id, "normal_n": normal, "tangent_n": tangent, "moment_nm": moment,
                           "friction_slack_n": c.mu * normal - abs(tangent), "normal_slack_n": c.normal_cap - normal,
                           "cone_violation_n": cone, "cap_violation_n": cap, "disabled_violation_n": disabled,
                           "edge_violation_n": edge_error, "passed": max(cone, cap, disabled, edge_error) <= force_tol})
        radius = max(math.hypot(c.position[0] - design.reference_origin[0], c.position[1] - design.reference_origin[1]) for c in design.contacts)
        moment_tol = 1e-8 * max(1e-3, abs(wrench[2]), math.fsum(abs(v) for v in sums[2]), radius * force_scale)
        residual = [math.fsum(column) + external for column, external in zip(sums, wrench)]
        passed = all(c["passed"] for c in checks) and max(abs(residual[0]), abs(residual[1])) <= force_tol and abs(residual[2]) <= moment_tol
        return {"passed": passed, "residual": residual, "force_tolerance_n": force_tol,
                "moment_tolerance_nm": moment_tol, "contacts": checks,
                "method": "Cartesian force sums, physical projections and direct cross products; no LP matrix"}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return {"passed": False, "error": f"malformed allocation: {exc}"}


def verify_witness(design, wrench, witness):
    try:
        y = witness.get("covector", [])
        if len(y) != 3 or len(wrench) != 3 or not _finite([*y, *wrench]):
            return {"passed": False, "error": "finite three-component covector and wrench required"}
        contributions = []
        for c in design.contacts:
            nx, ny = c.normal
            rx, ry = c.position[0] - design.reference_origin[0], c.position[1] - design.reference_origin[1]
            edge_values = []
            for sign in (-1, 1):
                fx, fy = nx - sign * c.mu * ny, ny + sign * c.mu * nx
                edge_values.append(math.fsum([y[0] * fx, y[1] * fy, y[2] * (rx * fy - ry * fx)]))
            support = c.normal_cap * max(0.0, *edge_values) if c.available else 0.0
            contributions.append({"id": c.id, "edge_projections_per_n": edge_values, "support": support})
        target = -math.fsum(w * v for w, v in zip(wrench, y))
        support = math.fsum(c["support"] for c in contributions)
        gap = target - support
        tolerance = 1e-8 * max(1.0, abs(target), abs(support))
        return {"passed": math.isfinite(gap) and gap > tolerance, "target_projection": target,
                "attainable_support": support, "gap": gap, "tolerance": tolerance, "contributions": contributions,
                "inequality": "(-external) dot y > sum(cap * max(0, edge_minus dot y, edge_plus dot y))",
                "precision": "floating-point support separation with reported tolerance, not exact arithmetic"}
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as exc:
        return {"passed": False, "error": f"malformed witness: {exc}"}
