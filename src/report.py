"""Static charts for the README."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _save(fig, path, sample):
    if sample:
        fig.text(0.5, 0.5, "SYNTHETIC DATA", fontsize=38, alpha=0.18,
                 ha="center", va="center", rotation=25)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def make_figures(out, grid, result, alerts, sample):
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(["Random month", "Random busy month", "Spike alert"],
           [result["random_any_month"], result["random_busy_month"],
            result["precision"]], color=["#bbb", "#888", "#2563eb"])
    ax.set_ylabel("Share followed by a recall")
    ax.set_title("Do spike alerts beat chance? (test period)")
    _save(fig, out / "fig_vs_chance.png", sample)

    fig, ax = plt.subplots(figsize=(6, 4))
    for mc, part in grid.groupby("min_count"):
        part = part.sort_values("k")
        ax.plot(part["recall_coverage"], part["precision"], marker="o",
                label=f"min {mc} complaints")
    ax.set_xlabel("Share of recalls caught")
    ax.set_ylabel("Share of alerts that were right")
    ax.set_title("Stricter vs looser alerts (tuning period)")
    ax.legend()
    _save(fig, out / "fig_tradeoff.png", sample)

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.hist(alerts.loc[alerts["hit"], "lead_months"], bins=range(1, 14),
            color="#2563eb", edgecolor="white")
    ax.set_xlabel("Months between alert and recall")
    ax.set_ylabel("True alerts")
    ax.set_title("How early was the warning?")
    _save(fig, out / "fig_lead_time.png", sample)
