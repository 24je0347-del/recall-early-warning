"""Spike alerts and honest evaluation against later recalls."""
import numpy as np
import pandas as pd

from . import config as C

KEY = ["make", "model", "model_year", "system"]


def month_no(s):
    """Turn dates into a running month number so gaps are easy to compute."""
    s = pd.to_datetime(s)
    return s.dt.year * 12 + s.dt.month - 1


def spike_mask(df, k, min_count):
    # Floor the spread at sqrt(mean), at least 1: a flat, quiet history
    # would otherwise make any tiny bump look like a huge spike.
    spread = np.maximum(df["base_std"], np.sqrt(np.maximum(df["base_mean"], 1)))
    return ((df["base_len"] >= C.BASELINE_MONTHS)
            & (df["n"] >= min_count)
            & (df["n"] >= df["base_mean"] + k * spread))


def first_of_episode(alerts):
    """Keep one alert per episode: skip those within the cooldown of the last kept."""
    alerts = alerts.sort_values(KEY + ["m"])
    keep, last_key, last_m = [], None, None
    for row in alerts[KEY + ["m"]].itertuples(index=False, name=None):
        key, m = row[:-1], row[-1]
        new = key != last_key or m - last_m >= C.COOLDOWN_MONTHS
        keep.append(new)
        if new:
            last_key, last_m = key, m
    return alerts[np.array(keep, dtype=bool)]


def label(points, recalls):
    """For each (vehicle, month): months to the next recall, months since the last."""
    out = points.sort_values("m").reset_index(drop=True)
    r = recalls[KEY + ["m"]].rename(columns={"m": "recall_m"}).sort_values("recall_m")
    nxt = pd.merge_asof(out, r, left_on="m", right_on="recall_m", by=KEY,
                        direction="forward", allow_exact_matches=False)
    prv = pd.merge_asof(out, r, left_on="m", right_on="recall_m", by=KEY,
                        direction="backward", allow_exact_matches=True)
    out["lead_months"] = nxt["recall_m"] - out["m"]
    out["since_recall"] = out["m"] - prv["recall_m"]
    out["hit"] = out["lead_months"] <= C.HORIZON_MONTHS
    out["post_recall"] = out["since_recall"] <= C.POST_RECALL_MONTHS
    return out


def evaluate(scored, recalls, k, min_count, start_m, end_m):
    """Score alerts and recalls in the month range [start_m, end_m)."""
    last_m = scored["m"].max()
    alerts = label(first_of_episode(scored[spike_mask(scored, k, min_count)]), recalls)

    def usable(d):
        # the full follow-up window must be visible inside this period
        full = d["m"] + C.HORIZON_MONTHS <= min(last_m, end_m - 1)
        return d[(d["m"] >= start_m) & full & ~d["post_recall"]]

    a = usable(alerts)

    # Recalls: was there an alert in the HORIZON months before?
    rec = recalls[(recalls["m"] >= start_m) & (recalls["m"] < end_m)
                  & (recalls["m"] <= last_m)]
    pairs = rec[KEY + ["m"]].merge(alerts[KEY + ["m"]], on=KEY, suffixes=("", "_alert"))
    gap = pairs["m"] - pairs["m_alert"]
    caught = pairs[(gap >= 1) & (gap <= C.HORIZON_MONTHS)][KEY + ["m"]].drop_duplicates()

    precision = a["hit"].mean() if len(a) else 0.0
    coverage = len(caught) / len(rec) if len(rec) else 0.0
    total = precision + coverage
    return {
        "k": k, "min_count": min_count,
        "alerts": len(a), "true_alerts": int(a["hit"].sum()),
        "precision": precision,
        "recalls": len(rec), "recalls_caught": len(caught),
        "recall_coverage": coverage,
        "f1": 2 * precision * coverage / total if total else 0.0,
        "median_lead_months": float(a.loc[a["hit"], "lead_months"].median())
        if a["hit"].any() else None,
    }, a


def base_rate(scored, recalls, min_count, start_m):
    """Precision you would get by picking months at random (the bar to beat)."""
    pool = scored[(scored["m"] >= start_m)
                  & (scored["m"] + C.HORIZON_MONTHS <= scored["m"].max())
                  & (scored["base_len"] >= C.BASELINE_MONTHS)]
    rates = {}
    for name, part in [("any_month", pool),
                       ("busy_month", pool[pool["n"] >= min_count])]:
        lab = label(part[KEY + ["m"]], recalls)
        lab = lab[~lab["post_recall"]]
        rates[name] = float(lab["hit"].mean()) if len(lab) else 0.0
    return rates
