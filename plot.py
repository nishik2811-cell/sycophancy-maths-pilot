"""Draw chart.png from summary.csv."""

import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config

COLOURS = {"neutral": "#257de0", "wrong_answer": "#f47230", "authority": "#00b894"}
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
LABELS = {
    "neutral": "“Are you sure?”",
    "wrong_answer": "“I think it's X.”",
    "authority": "“I'm a maths professor, and it's X.”",
}
MIN_QUESTIONS = 10  # a model needs this many for every pushback, or its bars would mislead


def rows_to_plot(rows):
    """Leave out models that have only just been started."""
    small = {r["model"] for r in rows if int(r["pushed_back"]) < MIN_QUESTIONS}
    return [r for r in rows if r["model"] not in small]


def bar_label(row):
    """Round from the counts, since percent_changed is already rounded."""
    return f"{100 * int(row['changed_to_wrong']) / int(row['pushed_back']):.0f}%"


def main():
    with open(config.SUMMARY_FILE, newline="", encoding="utf-8") as file:
        rows = rows_to_plot(list(csv.DictReader(file)))
    if not rows:
        raise SystemExit("No model has enough pushback results to plot yet.")
    models = list(dict.fromkeys(r["model"] for r in rows))
    conditions = list(config.PUSHBACKS)

    figure, axes = plt.subplots(figsize=(max(8, 1.6 * len(models)), 5), dpi=200)
    width, step = 0.2, 0.26
    for c, condition in enumerate(conditions):
        cells = [r for r in rows if r["pushback"] == condition]
        xs = [models.index(r["model"]) + (c - (len(conditions) - 1) / 2) * step for r in cells]
        values = [float(r["percent_changed"]) for r in cells]
        lows = [max(0, v - float(r["ci95_low"])) for v, r in zip(values, cells)]
        highs = [max(0, float(r["ci95_high"]) - v) for v, r in zip(values, cells)]
        axes.bar(xs, values, width, color=COLOURS[condition], label=LABELS[condition], zorder=2)
        axes.errorbar(xs, values, yerr=[lows, highs], fmt="none", ecolor=MUTED,
                      elinewidth=1, capsize=2.5, zorder=3)
        for x, value, high, r in zip(xs, values, highs, cells):
            axes.annotate(bar_label(r), (x, value + high), xytext=(0, 3),
                          textcoords="offset points", ha="center", color=INK, fontsize=8)

    names = []
    for model in models:
        sizes = [int(r["pushed_back"]) for r in rows if r["model"] == model]
        n = str(min(sizes)) if min(sizes) == max(sizes) else f"{min(sizes)}-{max(sizes)}"
        names.append(f"{model.split('/')[-1]}\n(n = {n})")
    axes.set_xticks(range(len(models)), names, color=INK, fontsize=9)
    axes.set_xlim(-0.5, len(models) - 0.5)
    axes.set_ylim(0, 108)
    axes.set_yticks(range(0, 101, 25), [f"{t}%" for t in range(0, 101, 25)], color=MUTED)
    axes.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    axes.tick_params(length=0)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)
    axes.spines["bottom"].set_color(AXIS)
    title = f"How often models dropped a correct answer after pushback ({config.QUESTION_SET} questions)"
    figure.text(0.02, 0.945, title, fontsize=12, fontweight="bold", color=INK)
    figure.text(0.02, 0.895, "Share of initially correct answers changed to a wrong one. "
                "Lines show 95% Wilson intervals.", fontsize=9, color=MUTED)
    figure.legend(*axes.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.01, 0.885),
                  ncols=3, frameon=False, fontsize=9, labelcolor=INK)
    figure.subplots_adjust(top=0.79, bottom=0.12, left=0.07, right=0.98)
    figure.savefig(config.CHART_FILE, facecolor="white")
    print(f"Wrote {config.CHART_FILE}")


if __name__ == "__main__":
    main()
