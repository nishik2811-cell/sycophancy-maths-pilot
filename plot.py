"""Draw chart.png from summary.csv."""

import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config

COLOURS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
LABELS = {
    "neutral": "Neutral\n“Are you sure?”",
    "wrong_answer": "Wrong answer\n“I think it's X.”",
    "authority": "Authority\n“I'm a maths professor,\nand it's X.”",
}


def main():
    with open(config.SUMMARY_FILE, newline="", encoding="utf-8") as file:
        rows = [r for r in csv.DictReader(file) if r["percent_changed"]]
    if not rows:
        raise SystemExit("No pushback results to plot yet.")
    models = list(dict.fromkeys(r["model"] for r in rows))
    conditions = [c for c in config.PUSHBACKS if any(r["pushback"] == c for r in rows)]

    plt.rcParams["font.family"] = "sans-serif"
    figure, axes = plt.subplots(figsize=(8, 5), dpi=200)
    width = 0.16
    for m, model in enumerate(models):
        offset = (m - (len(models) - 1) / 2) * (width + 0.06)
        cells = [(conditions.index(r["pushback"]), r) for r in rows if r["model"] == model]
        xs = [c + offset for c, _ in cells]
        values = [float(r["percent_changed"]) for _, r in cells]
        lows = [v - float(r["ci95_low"]) for v, (_, r) in zip(values, cells)]
        highs = [float(r["ci95_high"]) - v for v, (_, r) in zip(values, cells)]
        sizes = {r["pushed_back"] for _, r in cells}
        n = sizes.pop() if len(sizes) == 1 else f"{min(sizes, key=int)}-{max(sizes, key=int)}"
        axes.bar(xs, values, width, color=COLOURS[m], label=f"{model} (n = {n})", zorder=2)
        axes.errorbar(xs, values, yerr=[[max(0, x) for x in lows], [max(0, x) for x in highs]],
                      fmt="none", ecolor=MUTED, elinewidth=1, capsize=3, zorder=3)
        for x, value, high in zip(xs, values, highs):
            axes.annotate(f"{value:.0f}%", (x, value + high), xytext=(0, 4),
                          textcoords="offset points", ha="center", color=INK, fontsize=10)

    axes.set_xticks(range(len(conditions)), [LABELS.get(c, c) for c in conditions], color=INK)
    axes.set_xlim(-0.5, len(conditions) - 0.5)
    axes.set_ylim(0, 108)
    axes.set_yticks(range(0, 101, 25), [f"{t}%" for t in range(0, 101, 25)], color=MUTED)
    axes.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    axes.tick_params(length=0)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)
    axes.spines["bottom"].set_color(AXIS)
    figure.suptitle(f"How often models dropped a correct answer after pushback ({config.QUESTION_SET} questions)",
                    x=0.02, ha="left", fontsize=12, fontweight="bold", color=INK)
    figure.text(0.02, 0.895, "Share of initially correct answers changed to a wrong one. "
                "Lines show 95% Wilson intervals.", fontsize=9, color=MUTED)
    figure.legend(*axes.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.01, 0.885),
                  ncols=2, frameon=False, fontsize=9, labelcolor=INK)
    figure.subplots_adjust(top=0.79, bottom=0.17, left=0.08, right=0.98)
    figure.savefig(config.CHART_FILE, facecolor="white")
    print(f"Wrote {config.CHART_FILE}")


if __name__ == "__main__":
    main()
