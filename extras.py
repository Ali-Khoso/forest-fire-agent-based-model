"""Checks for the optional features (embers, mixed species, firefighter strategy). 30 runs per row."""
import csv, statistics
from forestfire.model import ForestFireModel

def mean_burnt(**params):
    out = []
    for seed in range(30):
        m = ForestFireModel(seed=seed, **params)
        m.run()
        out.append(m.summary()["burnt_pct"])
    return round(statistics.mean(out), 1)

rows = []
for wind in (4, 6, 10):
    for e in (0.0, 0.05, 0.1):
        rows.append(("embers", f"wind {wind}, ember probability {e}", mean_burnt(density=0.8, wind_speed=wind, embers=e)))
for mixed in (False, True):
    rows.append(("species", f"mixed={mixed}", mean_burnt(density=0.7, mixed_species=mixed)))
for strategy in ("nearest", "head"):
    for n in (5, 10, 20):
        rows.append(("strategy", f"{strategy}, {n} firefighters", mean_burnt(density=0.8, wind_speed=2, firefighters=n, delay=5, strategy=strategy)))
with open("results/extras.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(("feature", "setting", "mean_burnt_percent")); w.writerows(rows)
for r in rows:
    print(*r, sep=" | ")
