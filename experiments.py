"""Run all four experiments and save CSV files and graphs.  Usage: python experiments.py"""
from multiprocessing import Pool

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import ListedColormap

from forestfire.model import ForestFireModel

REPS = 30
COLORS = ["#efe6d5", "#2e7d32", "#ff6f00", "#424242", "#1e88e5"]  # empty, healthy, burning, burnt, saved


def one_run(job):
    name, params, seed = job
    model = ForestFireModel(seed=seed, **params)
    out = model.run()
    g, mid = model.state_grid, model.width // 2
    east, west = int((g[mid + 1:] == 3).sum()), int((g[:mid] == 3).sum())
    return {"experiment": name, **params, "seed": seed, **out,
            "downwind_share": 100 * east / max(1, east + west)}


def jobs():
    for i in range(13):
        yield "density", {"density": round(0.30 + 0.05 * i, 2)}
    for w in (0, 2, 4, 6, 8, 10):
        yield "wind", {"density": 0.8, "wind_speed": w}
    for h in range(8):
        yield "humidity", {"density": 0.7, "humidity": h / 10}
    for delay in (5, 15, 25):
        for n in (0, 2, 5, 10, 20, 40):
            yield "firefighters", {"density": 0.8, "firefighters": n, "delay": delay}


def line(ax, df, x, y="burnt_pct", **kw):
    s = df.groupby(x)[y].agg(["mean", "std"])
    ax.errorbar(s.index, s["mean"], yerr=s["std"], marker="o", capsize=3, **kw)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(f"figures/{name}.png", dpi=180)
    plt.close(fig)


def graphs(df):
    for name, x, label, title in [
        ("density", "density", "Tree density", "Effect of tree density"),
        ("humidity", "humidity", "Humidity (0 = dry)", "Effect of humidity (density 0.7)"),
    ]:
        fig, ax = plt.subplots(figsize=(6.4, 3.6))
        line(ax, df[df.experiment == name], x, color="#c62828")
        ax.set(xlabel=label, ylabel="Trees burnt (%)", title=title, ylim=(-5, 105))
        ax.grid(alpha=.3)
        save(fig, name)

    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    w = df[df.experiment == "wind"]
    line(ax, w, "wind_speed", color="#c62828", label="Trees burnt (%)")
    line(ax, w, "wind_speed", "downwind_share", color="#1565c0", label="Burnt area on downwind half (%)")
    ax.set(xlabel="Wind speed (m/s)", ylabel="Percent", title="Effect of wind (density 0.8)", ylim=(-5, 115))
    ax.legend(); ax.grid(alpha=.3)
    save(fig, "wind")

    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    f = df[df.experiment == "firefighters"]
    for delay, part in f.groupby("delay"):
        line(ax, part, "firefighters", label=f"start after {int(delay)} steps")
    ax.set(xlabel="Number of firefighters", ylabel="Trees burnt (%)",
           title="Effect of firefighters (density 0.8)", ylim=(-5, 105))
    ax.legend(); ax.grid(alpha=.3)
    save(fig, "firefighters")


def draw(ax, model, title):
    ax.imshow(model.state_grid.T, origin="lower", cmap=ListedColormap(COLORS), vmin=0, vmax=4,
              interpolation="nearest")
    ax.set_title(title, fontsize=10)
    ax.set_xticks([]); ax.set_yticks([])


def screenshots():
    fig, axes = plt.subplots(1, 4, figsize=(10, 2.8))
    m = ForestFireModel(density=0.75, seed=3)
    for ax, t in zip(axes, (0, 12, 25, 200)):
        while m.running and m.steps < t:
            m.step()
        draw(ax, m, f"step {m.steps}" if t < 200 else f"end (step {m.steps})")
    save(fig, "snapshots")

    fig, axes = plt.subplots(1, 3, figsize=(9, 3.3))
    cases = [("No wind", {}), ("East wind 6 m/s", {"wind_speed": 6}),
             ("10 firefighters", {"firefighters": 10})]
    for ax, (title, p) in zip(axes, cases):
        m = ForestFireModel(density=0.8, seed=4, **p)
        m.run()
        draw(ax, m, title)
        for ff in m.firefighters:
            ax.plot(*ff.pos, "o", color="red", ms=4, mec="white")
    save(fig, "comparison")

    m = ForestFireModel(density=0.75, seed=3)
    m.run()
    h = pd.DataFrame(m.history)
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    for col, color in (("healthy", COLORS[1]), ("burning", COLORS[2]), ("burnt", COLORS[3])):
        ax.plot(h["step"], h[col], color=color, label=col)
    ax.set(xlabel="Step", ylabel="Number of trees", title="One fire over time (density 0.75)")
    ax.legend(); ax.grid(alpha=.3)
    save(fig, "timeseries")


if __name__ == "__main__":
    all_jobs = [(n, p, seed) for n, p in jobs() for seed in range(REPS)]
    with Pool() as pool:
        df = pd.DataFrame(pool.map(one_run, all_jobs, chunksize=4))
    df.to_csv("results/all_runs.csv", index=False)
    keys = ["experiment", "density", "wind_speed", "humidity", "firefighters", "delay"]
    summary = (df.groupby(keys, dropna=False)[["burnt_pct", "duration", "peak_burning", "downwind_share"]]
               .mean().round(1).reset_index())
    summary.to_csv("results/summary.csv", index=False)
    graphs(df)
    screenshots()
    print(summary.to_string(index=False))
