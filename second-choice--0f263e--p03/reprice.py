"""Price accepted substitutions, compare frozen and reoptimized orders on the same customers."""
import argparse
import csv
import random
import statistics
import tempfile
from pathlib import Path

from audit import trial
from model import replay
from service_cost import frontier, order_at, order_lines, prices
from study import DEFAULT, bootstrap, read_design, write_csv

DEFAULT_FEES = "0,0.1,0.25,0.5,1,2,4"


def reprice(path, out, fees):
    design,shelf = read_design(path)
    paired,aggregate,crossings,envelope = [],[],[],[]
    for reg in design["regimes"]:
        name = reg["name"]
        groups = {}
        frozen_metrics = []
        for lo,hi,stock,intercept,slope in frontier(order_lines(reg["prob"],shelf),max(fees)):
            envelope.append(dict(regime=name,low_fee=lo,high_fee=hi,stock_A=stock[0],stock_B=stock[1],
                                 expected_base_cost=intercept,expected_substitutions=slope))
        for rep in range(design["replicates"]):
            _,_,models,days = trial(design,reg,rep,shelf)
            lines = {name:order_lines(probs,shelf) for name,probs in models.items()}
            original = {method:order_at(c,0) for method,c in lines.items()}
            scored = {}
            def evaluate(stock):
                if stock not in scored:
                    scored[stock] = replay(days,stock,shelf)
                return scored[stock]
            def replacements(result):
                return (result["sold"]-result["first"])/len(days)
            if "exposure" in original:
                naive = evaluate(original["naive"])
                exposure = evaluate(original["exposure"])
                frozen_metrics.append((naive["cost"]-exposure["cost"],replacements(exposure)-replacements(naive)))
            for fee in fees:
                for policy in ("frozen","reoptimized"):
                    stock_by_method = original if policy=="frozen" else {
                        method:order_at(curves,fee) for method,curves in lines.items()}
                    base = evaluate(stock_by_method["naive"])
                    baseline_cost = base["cost"]+fee*replacements(base)
                    for method,stock in stock_by_method.items():
                        r = evaluate(stock)
                        swaps = replacements(r)
                        cost = r["cost"]+fee*swaps
                        row = dict(regime=name,rep=rep,fee=fee,policy=policy,method=method,
                                   stock_A=stock[0],stock_B=stock[1],base_cost=r["cost"],
                                   swaps_per_day=swaps,cost=cost,fill=r["fill"],first_fill=r["first_fill"],
                                   saving=baseline_cost-cost,changed=stock!=original[method])
                        paired.append(row)
                        groups.setdefault((fee,policy,method),[]).append(row)
        if frozen_metrics:
            saving,extra = map(statistics.fmean,zip(*frozen_metrics))
        else:
            saving,extra = None,None
        root = saving/extra if extra and saving/extra >= 0 else None
        crossings.append(dict(regime=name,matched=len(frozen_metrics),saving_at_zero=saving,
                              extra_substitutions=extra,break_even_fee=root))
        for (fee,policy,method),rows in groups.items():
            savings = [r["saving"] for r in rows]
            # Paired bootstrap for exposure, the prespecified subject of the extension.
            m,lo,hi = (bootstrap(savings,random.Random(f"{design['seed']}|{name}|{fee}|{policy}"))
                       if method=="exposure" else (statistics.fmean(savings),None,None))
            entry = dict(regime=name,fee=fee,policy=policy,method=method,matched=len(rows),
                         changed=sum(r["changed"] for r in rows),saving=m,lo95=lo,hi95=hi)
            for key in ("cost","base_cost","swaps_per_day","fill","first_fill"):
                values = [r[key] for r in rows if r[key] is not None]
                entry[key] = statistics.fmean(values) if values else None
            aggregate.append(entry)
    reports = {"repriced-replicates.csv": paired, "repriced-summary.csv": aggregate,
               "frozen-crossings.csv": crossings, "oracle-frontier.csv": envelope}
    publish_reports(out, reports)


def publish_reports(out, reports):
    """Prepare every table before replacing a previous result set."""
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out, prefix=".reprice-") as temp:
        stage = Path(temp)
        for name, rows in reports.items():
            if not rows:
                raise ValueError(f"cannot publish empty table {name}")
            write_csv(stage / name, rows)

        # Serialize publishers so two concurrent runs cannot leave a mixed set.
        lock = out / ".reprice-publishing"
        lock.mkdir()
        backups = {}
        published = []
        try:
            for name in reports:
                target = out / name
                if target.is_symlink() or (target.exists() and not target.is_file()):
                    raise ValueError(f"output is not a regular file: {target}")
            for name in reports:
                target = out / name
                if target.exists():
                    backup = stage / (name + ".previous")
                    target.replace(backup)
                    backups[target] = backup
                (stage / name).replace(target)
                published.append(target)
        except BaseException:
            for target in reversed(published):
                target.unlink()
            for target, backup in backups.items():
                backup.replace(target)
            raise
        finally:
            lock.rmdir()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design",type=Path,default=DEFAULT)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--fees",default=DEFAULT_FEES)
    args = parser.parse_args()
    try:
        reprice(args.design,args.out,prices(args.fees))
    except (OSError,ValueError,TypeError,KeyError,csv.Error) as e:
        parser.exit(2,f"error: {e}\n")
