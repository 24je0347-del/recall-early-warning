"""All tunable settings live here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Scope
MODEL_YEAR_MIN = 2010
MODEL_YEAR_MAX = 2022

# Spike rule
BASELINE_MONTHS = 12          # compare each month with the previous 12
MIN_COUNT_GRID = [3, 5, 8]    # minimum complaints in a month to raise an alert
K_GRID = [2.0, 3.0, 4.0]      # how many "standard deviations" above normal
COOLDOWN_MONTHS = 6           # alerts closer than this count as one

# Evaluation
HORIZON_MONTHS = 12           # a recall within 12 months after an alert = hit
POST_RECALL_MONTHS = 6        # months after a recall are noisy (publicity)
SPLIT_MONTH = "2020-01-01"    # tune before this date, report results after it


def paths(sample: bool):
    """Sample (fake) and real runs never share files."""
    data = ROOT / "data" / ("sample" if sample else "raw")
    out = ROOT / ("outputs_sample" if sample else "outputs")
    out.mkdir(exist_ok=True)
    return data, out, out / "recalls.duckdb"
