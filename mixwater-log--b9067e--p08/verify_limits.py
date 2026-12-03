"""Check both thermometric scales through the public CLI; temperatures below are in °F."""
from pathlib import Path
import math
import tempfile
from verify import run


def to_scale(f, unit):
    return f if unit == "F" else (f - 32) / 1.8


def close(actual, expected):
    assert math.isclose(actual, expected, abs_tol=2e-8), (actual, expected)


def command(unit, target, *, profile="summer-baguettes", room=90, flour=90, preferment=90, supply=None):
    conv = lambda x: to_scale(x, unit)
    args = ["plan",profile,"--unit",unit,"--room",conv(room),"--flour",conv(flour),"--target",conv(target)]
    if preferment is not None:
        args += ["--preferment",conv(preferment)]
    if supply is not None:
        args += ["--available",*map(conv,supply)]
    return args


def check_phase(db):
    for unit in ("F", "C"):
        for water, state in [(15,"below_freezing"), (31.99,"below_freezing"), (32,"freezing_point"),
                             (32.01,"liquid"), (211.99,"liquid"), (212,"boiling_point"), (212.01,"above_boiling")]:
            target = (270 + 23 + water)/4
            args = command(unit, target)
            r = run(db,args)
            close(r["water"], to_scale(water,unit))
            assert r["liquid_water"]["median_state"] == state
            assert r["liquid_water"]["range_end_states"] == [state,state]
            close(r["liquid_water"]["freezing"], to_scale(32,unit))
            close(r["liquid_water"]["boiling"], to_scale(212,unit))
            text = run(db,args,plain=True)
            if state != "liquid":
                assert "理论所需水温" in text and "建议用水" not in text
    print("1 atm phase check        F and C agree at 15, 31.99, 32, 32.01, 211.99, 212 and 212.01°F")
    for unit in ("F","C"):
        r = run(db,command(unit,77,supply=(10,20)))
        assert r["liquid_water"]["median_state"] == "below_freezing"
        assert r["availability"]["median_status"] == "within"
    print("independent constraints  theoretical 15°F inside reported 10–20°F supply, below freezing in both units")


def check_options(db):
    run(db,["import","examples/training.json"])
    for unit in ("F","C"):
        def get(target, supply, profile="summer-baguettes", room=90, flour=90, preferment=90):
            args = command(unit,target,profile=profile,room=room,flour=flour,preferment=preferment,supply=supply)
            return run(db,args)["target_options"]

        def interval(data, low, high, closed=(True,True)):
            assert data["endpoint_included"] == list(closed), data
            for actual, expected in zip(data["limits"], (low,high)):
                close(actual,to_scale(expected,unit))

        assert get(77,None)["status"] == "supply_not_entered"
        for bounds in [(10,20),(20,32),(32,32),(212,212),(212,220)]:
            options = get(77,bounds)
            assert options["status"] == "no_liquid_supply"
            assert all(options[k] is None for k in ("water", "median_targets","all_factor_targets"))

        options = get(77,(60,70))
        assert options["status"] == "outside"
        interval(options["water"],60,70)
        interval(options["median_targets"],88.25,90.75)
        assert options["all_factor_targets"] == options["median_targets"]
        for bounds, limits, ends in [((10,70),(32,70),(False,True)), ((210,220),(210,212),(True,False)),
                                     ((15,220),(32,212),(False,False)), ((60,60),(60,60),(True,True))]:
            options = get(77,bounds)
            interval(options["water"],*limits,ends)
            interval(options["median_targets"],(293+limits[0])/4,(293+limits[1])/4,ends)

        def mixed(bounds):
            return get(76,bounds,profile="house-white",room=74,flour=72,preferment=None)
        options = mixed((55,64))
        assert options["status"] == "within"
        interval(options["median_targets"],75,78)
        interval(options["all_factor_targets"],76,230/3)
        interval(mixed((55,62))["all_factor_targets"],76,76)
        assert mixed((57,60))["all_factor_targets"] is None

        edge_args = command(unit,203/3,profile="house-white",room=74,flour=72,preferment=None,supply=(28,40))
        edge = run(db,edge_args)
        assert edge["liquid_water"]["range_end_states"] == ["below_freezing","liquid"]
        assert edge["target_options"]["status"] == "within"
        assert "历史极值" in run(db,edge_args,plain=True)
        # Only common point would require water at freezing for the largest factor.
        assert mixed((32,39))["all_factor_targets"] is None
        for target, bounds in [((293+32)/4,(32,40)), ((293+212)/4,(210,212))]:
            assert get(target,bounds)["status"] == "outside"
        for bounds in [(10,20),(60,70)]:
            text = run(db,command(unit,77,supply=bounds),plain=True)
            assert "建议值在可用范围" not in text and "建议用水" not in text
        # Realistic new input readings in the review scenario, still a constructed next batch.
        revised = command(unit,77,room=90,flour=66,preferment=67,supply=(60,70))
        report = run(db,revised)
        close(report["water"],to_scale(62,unit))
        assert report["target_options"]["status"] == "within"
        assert "建议用水" in run(db,revised,plain=True)
    print("supply and phase limits   empty, solid/steam, boundary-only, singleton and partially liquid ranges checked in F and C")
    print("inverse model             review target 77°F needs 15°F; 60–70°F supply models 88.25–90.75°F; revised inputs yield 62°F")
    print("historical variation      55–64°F supply → median target 75–78°F; common targets 76–76.66666667°F")
    print("endpoint logic            55–62°F admits one common target; 57–60°F and (32,39]°F admit none")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="mixwater-phase-") as d:
        db = Path(d) / "test.sqlite"
        run(db,["import","examples/published.json"])
        check_phase(db)
        check_options(db)
