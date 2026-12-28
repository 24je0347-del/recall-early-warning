"""Writes FAKE files in NHTSA's layout, only to check that the code runs.
Makes and models are invented. Never report results from this data."""
import numpy as np


def make(folder, n_vehicles=300, seed=7):
    rng = np.random.default_rng(seed)
    folder.mkdir(parents=True, exist_ok=True)
    systems = ["ENGINE AND ENGINE COOLING", "SERVICE BRAKES, HYDRAULIC:PEDAL",
               "STEERING:COLUMN", "ELECTRICAL SYSTEM:BATTERY", "AIR BAGS:FRONTAL"]
    words = ["ENGINE STALL", "SMOKE FROM HOOD", "STRANGE NOISE", "FLUID LEAK",
             "WARNING LIGHT ON", "LOSS OF POWER"]
    cmpl, rcl, odino, camp = [], [], 0, 0

    def date(months_since_2012):
        y, m = divmod(int(months_since_2012), 12)
        return f"{2012 + y}{m + 1:02d}15"

    for v in range(n_vehicles):
        mk, md = f"FAKEMAKE{v % 8}", f"MODEL{v}"
        year = int(rng.integers(2012, 2021))
        system = systems[int(rng.integers(len(systems)))]
        start = (year - 2012) * 12
        counts = rng.poisson(rng.uniform(0.2, 2.0), 180 - start)
        story = rng.random()
        if story < 0.55:          # a ramp of complaints somewhere in the series
            at = int(rng.integers(14, max(15, len(counts) - 14)))
            counts[at:at + 3] += rng.poisson(12, len(counts[at:at + 3]))
            if story < 0.35:      # ...followed by a recall
                camp += 1
                r = [""] * 29
                r[1], r[2], r[3], r[4] = f"F{camp:06d}", mk, md, str(year)
                r[6], r[10] = system, "V"
                r[15] = date(min(start + at + int(rng.integers(2, 11)), 179))
                rcl.append("\t".join(r))
        for i, n in enumerate(counts):
            for _ in range(n):
                odino += 1
                c = [""] * 49
                c[1], c[3], c[4], c[5] = str(odino), mk, md, str(year)
                c[6], c[8], c[11] = "N", "N", system
                c[16] = date(start + i)
                c[19] = words[int(rng.integers(len(words)))]
                c[45] = "V"
                cmpl.append("\t".join(c))

    (folder / "FLAT_CMPL.txt").write_text("\n".join(cmpl) + "\n")
    (folder / "FLAT_RCL.txt").write_text("\n".join(rcl) + "\n")
    print(f"Wrote FAKE data: {len(cmpl):,} complaints, {len(rcl)} recalls")
