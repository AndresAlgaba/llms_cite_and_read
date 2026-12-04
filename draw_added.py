import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from paper_style import ENTITY_STYLE, REFERENCE, model_handle, percent_axis, save, setup, style_axis


def draw(results_dir: Path, output_dir: Path) -> None:
    with (results_dir / "added_source_rates.csv").open(newline="", encoding="utf-8") as handle:
        profiles = list(csv.DictReader(handle))
    with (results_dir / "added_source_pooled.csv").open(newline="", encoding="utf-8") as handle:
        pooled = {(row["model"], row["condition"]): row for row in csv.DictReader(handle)}
    setup()
    fig, ax = plt.subplots(figsize=(3.4, 2.5), dpi=300)
    models = [("GPT-5.5", -0.17, -0.08, "right"), ("Claude Opus 4.8", 0.17, 0.08, "left")]
    for position, condition in enumerate(("supplied", "withheld")):
        for model, offset, label_offset, alignment in models:
            style = ENTITY_STYLE[model]
            x = position + offset
            for row in profiles:
                if (row["model"], row["condition"]) == (model, condition):
                    share = int(row["selected"]) / int(row["appearances"])
                    for _ in range(int(row["source_count"])):
                        ax.plot(
                            x, share, marker=style["marker"], color=style["color"],
                            markersize=2.6, markerfacecolor="white", markeredgewidth=0.6,
                            linestyle="", alpha=0.85, zorder=2,
                        )
            total = pooled[model, condition]
            share = int(total["selected"]) / int(total["appearances"])
            ax.plot(x, share, marker=style["marker"], color=style["color"],
                    markersize=6.2, linestyle="", zorder=3)
            ax.text(x + label_offset, share + 0.045, f"{total['selected']}/{total['appearances']}",
                    fontsize=5.5, ha=alignment, color=style["color"], zorder=4)
    ax.axhline(0.5, color=REFERENCE, linestyle=":", linewidth=0.7, zorder=1)
    ax.set_xticks([0, 1], labels=["Excerpt\nsupplied", "Excerpt\nwithheld"])
    ax.set_xlim(-0.6, 1.6)
    percent_axis(ax, 1.0, step=0.2)
    ax.set_ylim(-0.04, 1.04)
    ax.set_ylabel("Added source selected")
    ax.legend(handles=[model_handle(model) for model, _, _, _ in models],
              frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2,
              handletextpad=0.4, columnspacing=1.6, borderaxespad=0.2)
    style_axis(ax)
    fig.subplots_adjust(left=0.18, right=0.98, bottom=0.17, top=0.90)
    save(fig, "figA3_added_sources", output_dir)
