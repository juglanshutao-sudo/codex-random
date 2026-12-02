"""Compare the ideal-gas model to ASHRAE Table 5 and two fog-boundary estimates."""
import json
from importlib.metadata import version

from fog_mixer import mix
from oracle import reference

SOURCE = "https://handbook.ashrae.org/Handbooks/F25/SI/f25_ch01/f25_ch01_si.aspx"
# ASHRAE Handbook, Fundamentals (2025), ch. 1 Table 5: saturated at 101.325 kPa.
SATURATED_REFERENCE = ((0, .0037900), (20, .014761), (30, .027333), (50, .086863), (60, .15354))


def air(t, rh, flow):
    return {"temperature_c": t, "rh_percent": rh, "dry_flow_kg_s": flow}


def fraction_case(fraction):
    return {"pressure_kpa": 101.325, "streams": [air(5, 80, 1-fraction), air(35, 80, fraction)]}


def boundary(is_fog, low, high):
    left = is_fog(fraction_case(low))
    assert left != is_fog(fraction_case(high))
    for _ in range(44):
        mid = (low + high)/2
        if is_fog(fraction_case(mid)) == left:
            low = mid
        else:
            high = mid
    return (low + high)/2


def main():
    saturated = []
    for t, target in SATURATED_REFERENCE:
        result = mix({"pressure_kpa": 101.325, "streams": [air(t, 100, 1), air(t, 100, 1)]})
        model = result["outlet"]["vapor_kg_kg_da"]
        saturated.append({"temperature_c": t, "model_w_kg_kg_da": model,
                          "table_w_kg_kg_da": target, "model_minus_table_g_kg_da": (model-target)*1000,
                          "error_relative_to_table_percent": 100*(model-target)/target})
    estimates = []
    for low, high in ((.09, .10), (.68, .70)):
        primary = boundary(lambda c: mix(c)["outlet"]["phase"] == "fog", low, high)
        alternate = boundary(lambda c: reference(c)[2] > 0, low, high)
        estimates.append({"if97_warm_share": primary, "psychrolib_warm_share": alternate,
                          "spread_percentage_points": 100*abs(primary-alternate)})
    disputed = fraction_case(.09390)
    primary = mix(disputed)
    alternate = reference(disputed)
    assert primary["outlet"]["phase"] == "unsaturated" and alternate[2] > 0
    assert abs(saturated[-1]["model_minus_table_g_kg_da"] + 1.10311) < .00002
    print(json.dumps({"source": SOURCE, "table": 5, "psychrolib": version("psychrolib"),
                      "saturated_at_101_325_kpa": saturated, "fog_boundary_estimates": estimates,
                      "near_onset": {"case": disputed, "if97_phase": primary["outlet"]["phase"],
                                     "if97_trial_rh_percent": primary["all_vapor_trial"]["rh_percent"],
                                     "if97_liquid_g_kg_da": 1000*primary["outlet"]["liquid_kg_kg_da"],
                                     "psychrolib_phase": "fog", "psychrolib_liquid_g_kg_da": alternate[2]*1000}},
                     indent=2))


if __name__ == "__main__":
    main()
