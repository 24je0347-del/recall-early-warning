"""Run the whole project:  python run.py          (real data)
                          python run.py --sample (fake data, to test setup)"""
import argparse
import json

import pandas as pd

from src import config as C
from src.detect import KEY, base_rate, evaluate, month_no
from src.load import load
from src.report import make_figures

KEYWORDS = {"stall": "STALL", "fire or smoke": "FIRE|SMOKE|BURN",
            "loss of power": "LOSS OF POWER|LOST POWER",
            "without warning": "WITHOUT WARNING", "leak": "LEAK",
            "noise": "NOISE", "warning light": "WARNING LIGHT|CHECK ENGINE"}


def sql(con, name, **kw):
    text = (C.ROOT / "sql" / name).read_text()
    con.execute(text.format(**kw) if kw else text)


def keyword_table(con, alerts):
    """Do the complaints behind true alerts read differently from false alarms?"""
    a = alerts[KEY + ["month", "hit"]]
    con.register("a", a)
    cols = ", ".join(
        f"avg(CAST(regexp_matches(coalesce(description,''), '{p}') AS INT)) AS \"{n}\""
        for n, p in KEYWORDS.items())
    df = con.execute(f"""
        SELECT a.hit, {cols},
               avg(CAST(crash AS INT)) AS "crash flag",
               avg(CAST(fire AS INT))  AS "fire flag"
        FROM a JOIN complaints c
          USING (make, model, model_year, system, month)
        GROUP BY a.hit""").df()
    con.unregister("a")
    out = df.set_index("hit").T
    out = out.rename(columns={True: "true_alerts", False: "false_alarms"})
    out.index.name = "signal"
    return out.reset_index()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true")
    args = ap.parse_args()
    data_dir, out, db = C.paths(args.sample)

    if args.sample:
        from src.make_sample_data import make
        make(data_dir)

    con = load(data_dir, db, C.MODEL_YEAR_MIN, C.MODEL_YEAR_MAX)
    print("Cleaning and building monthly series ...")
    sql(con, "01_clean.sql")
    sql(con, "02_monthly.sql", baseline=C.BASELINE_MONTHS)

    # Only series that could ever alert are pulled into pandas (saves memory).
    lowest = min(C.MIN_COUNT_GRID)
    scored = con.execute(f"""
        SELECT s.* FROM scored s
        SEMI JOIN (SELECT DISTINCT make, model, model_year, system
                   FROM monthly WHERE n >= {lowest}) g
        USING (make, model, model_year, system)""").df()
    if scored.empty:
        raise SystemExit("No vehicle has enough complaints to analyse.")
    scored["m"] = month_no(scored["month"])
    # Recalls of vehicles with almost no complaints stay in: they count as misses.
    recalls = con.execute("SELECT * FROM recalls").df()
    recalls["m"] = month_no(recalls["month"])

    split = int(month_no(pd.Series([C.SPLIT_MONTH]))[0])
    first = (C.MODEL_YEAR_MIN - 1) * 12
    end = int(scored["m"].max()) + 1

    print("Tuning on the earlier period ...")
    grid = pd.DataFrame(
        [evaluate(scored, recalls, k, mc, first, split)[0]
         for k in C.K_GRID for mc in C.MIN_COUNT_GRID])
    grid.to_csv(out / "tuning_grid.csv", index=False)
    best = grid.sort_values("f1", ascending=False).iloc[0]
    k, min_count = float(best["k"]), int(best["min_count"])

    print("Testing on the later period ...")
    result, alerts = evaluate(scored, recalls, k, min_count, split, end)
    base = base_rate(scored, recalls, min_count, split)
    result["random_any_month"] = base["any_month"]
    result["random_busy_month"] = base["busy_month"]
    result["lift_vs_busy_month"] = (result["precision"] / base["busy_month"]
                                    if base["busy_month"] else None)
    result["synthetic_data"] = args.sample
    (out / "summary.json").write_text(json.dumps(result, indent=2))

    alerts = alerts.copy()
    alerts["month"] = pd.to_datetime(alerts["month"])
    alerts[KEY + ["month", "n", "base_mean", "hit", "lead_months"]].to_csv(
        out / "alerts.csv", index=False)

    # series for the dashboard: vehicles that alerted in the test period
    con.register("alerted", alerts[KEY].drop_duplicates())
    con.execute("""SELECT m.* FROM monthly m SEMI JOIN alerted
                   USING (make, model, model_year, system)""").df().to_csv(
        out / "monthly_alerted.csv", index=False)
    con.execute("""SELECT r.* FROM recalls r SEMI JOIN alerted
                   USING (make, model, model_year, system)""").df().to_csv(
        out / "recalls_alerted.csv", index=False)
    con.unregister("alerted")

    keywords = keyword_table(con, alerts)
    keywords.to_csv(out / "keywords.csv", index=False)
    make_figures(out, grid, result, alerts, args.sample)

    print(json.dumps(result, indent=2))
    print(f"\nDone. Results are in {out}/")


if __name__ == "__main__":
    main()
