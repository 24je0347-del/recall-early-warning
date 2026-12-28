import pandas as pd

from src.detect import KEY, first_of_episode, label, spike_mask

VEH = dict(make="A", model="B", model_year=2015, system="ENGINE")


def frame(ms, **extra):
    return pd.DataFrame([{**VEH, "m": m, **extra} for m in ms])


def test_spike_needs_history_and_volume():
    rows = pd.DataFrame({"n": [20, 20, 2], "base_mean": [2.0, 2.0, 0.0],
                         "base_std": [1.0, 1.0, 0.0], "base_len": [12, 5, 12]})
    assert spike_mask(rows, k=3, min_count=5).tolist() == [True, False, False]


def test_cooldown_merges_nearby_alerts():
    assert first_of_episode(frame([1, 2, 6, 7, 20]))["m"].tolist() == [1, 7, 20]


def test_recall_in_same_month_is_not_a_prediction():
    out = label(frame([100]), frame([100]))
    assert not out["hit"].iloc[0] and out["post_recall"].iloc[0]


def test_lead_time():
    out = label(frame([100, 80]), frame([105]))
    assert out.set_index("m")["lead_months"].to_dict() == {80: 25, 100: 5}
    assert out.set_index("m")["hit"].to_dict() == {80: False, 100: True}


def test_other_vehicle_recall_does_not_count():
    other = frame([105]).assign(model="Z")
    assert not label(frame([100])[KEY + ["m"]], other)["hit"].iloc[0]
