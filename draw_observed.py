from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from paper_style import (
    BETWEEN_STYLE, ENTITY_STYLE, NEUTRAL, WIDTH, interval_point, model_handle,
    percent_axis, save, setup, style_axis,
)

GPT = "GPT-5.5"
CLAUDE = "Claude Opus 4.8"
BOTH = "GPT-5.5 / Claude Opus 4.8"
Values = dict[tuple[str, str, str], dict[str, str]]


def point(ax: plt.Axes, x: float, row: dict[str, str], style: dict, hollow: bool = False) -> None:
    interval_point(ax, x, float(row["estimate"]), float(row["ci_low"]), float(row["ci_high"]), style, hollow=hollow)


def source_history(rows: Values, output_dir: Path) -> None:
    fig, axes = plt.subplot_mosaic(
        [["a", "b", "c"]], figsize=(WIDTH, 2.5), dpi=300,
        gridspec_kw={"width_ratios": [1.05, 1.05, 1.1]},
    )

    ax = axes["a"]
    for i, (name, style) in enumerate(((GPT, ENTITY_STYLE[GPT]), (CLAUDE, ENTITY_STYLE[CLAUDE]), (BOTH, BETWEEN_STYLE))):
        for measure, offset, hollow in (("search_exposure", -0.10, True), ("final_bibliography_identifiers", 0.10, False)):
            point(ax, i + offset, rows["3a", name, measure], style, hollow)
    ax.set_xticks([0, 1, 2], ["GPT-5.5,\ntwo runs", "Claude Opus 4.8,\ntwo runs", "Between\nsystems"])
    ax.set_xlim(-0.45, 2.45)
    percent_axis(ax, 0.6, step=0.2)
    ax.set_ylabel("Identifier overlap (Jaccard)")
    ax.legend(handles=[
        Line2D([], [], linestyle="", marker="o", color=NEUTRAL, markerfacecolor="white", markersize=3.6,
               markeredgewidth=0.8, label="Search results"),
        Line2D([], [], linestyle="", marker="o", color=NEUTRAL, markersize=3.6, label="Bibliographies"),
    ], frameon=False, loc="upper right")
    style_axis(ax, letter="a", title="Search and bibliography overlap")

    ax = axes["b"]
    for name, offset in ((GPT, -0.10), (CLAUDE, 0.10)):
        for i, measure in enumerate(("reviewed_search", "reviewed_own_return", "reviewed_final")):
            point(ax, i + offset, rows["3b", name, measure], ENTITY_STYLE[name])
    ax.set_xticks([0, 1, 2], ["Found", "Text\nreturned", "Cited"])
    ax.set_xlim(-0.45, 2.45)
    percent_axis(ax, 0.6, step=0.2)
    ax.set_ylabel("Share of professional references")
    ax.legend(handles=[model_handle(GPT), model_handle(CLAUDE)], frameon=False, loc="upper right")
    style_axis(ax, letter="b", title="Professional references")

    ax = axes["c"]
    for name, offset in ((GPT, -0.10), (CLAUDE, 0.10)):
        for position, measure in enumerate(("single_run", "two_run_union")):
            point(ax, position + offset, rows["3c", name, measure], ENTITY_STYLE[name])
    for position, measure in ((2, "one_run_each_provider"), (3, "all_four_runs")):
        point(ax, position, rows["3c", BOTH, measure], BETWEEN_STYLE)
    ax.set_xticks([0, 1, 2, 3], ["1 run", "2 runs,\nsame\nsystem", "1 run\neach\nsystem", "All\n4 runs"])
    ax.set_xlim(-0.45, 3.45)
    percent_axis(ax, 0.6, step=0.2)
    ax.set_ylabel("Professional references cited")
    style_axis(ax, letter="c", title="Combined citation coverage")
    fig.subplots_adjust(left=0.07, right=0.995, bottom=0.24, top=0.84, wspace=0.48)
    save(fig, "fig3_source_history", output_dir)


def source_access(rows: Values, output_dir: Path) -> None:
    fig, axes = plt.subplot_mosaic(
        [["a", "b"]], figsize=(WIDTH, 2.5), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.1]},
    )

    ax = axes["a"]
    for name, offset in ((GPT, -0.09), (CLAUDE, 0.09)):
        for i, measure in enumerate(("search_exposure", "own_text_returned")):
            point(ax, i + offset, rows["A1a", name, measure], ENTITY_STYLE[name])
    ax.set_xticks([0, 1], ["Appeared in\nsearch results", "Text\nreturned"])
    ax.set_xlim(-0.45, 1.45)
    percent_axis(ax, 1.0, step=0.2)
    ax.set_ylabel("Sources cited in final bibliography")
    ax.legend(handles=[model_handle(GPT), model_handle(CLAUDE)], frameon=False, loc="upper left")
    style_axis(ax, letter="a", title="Citation by recorded stage")

    ax = axes["b"]
    strata = [
        ("no_attempt_no_text", "No fetch attempt,\nno text returned"),
        ("text_without_recorded_failure", "Text returned,\nno failed fetch"),
        ("failed_without_later_text", "Fetch failed,\nno later return"),
    ]
    for i, (measure, _) in enumerate(strata):
        row = rows["A1b", CLAUDE, measure]
        share = float(row["estimate"])
        ax.bar(i, share, color=ENTITY_STYLE[CLAUDE]["color"], width=0.6, alpha=0.8)
        ax.text(i, share + 0.03, f"{row['cited']}/{row['observed']}", ha="center", va="bottom", fontsize=6)
    ax.set_xticks([0, 1, 2], [label for _, label in strata])
    ax.set_xlim(-0.5, 2.5)
    percent_axis(ax, 1.0, step=0.25)
    ax.set_ylabel("Sources cited")
    style_axis(ax, letter="b", title="Claude Opus 4.8 sources by fetch history")
    fig.subplots_adjust(left=0.08, right=0.99, bottom=0.22, top=0.84, wspace=0.42)
    save(fig, "figA1_source_access", output_dir)


def draw(results_dir: Path, output_dir: Path) -> None:
    with (results_dir / "observational_displays.csv").open(newline="") as source:
        rows = {(r["panel"], r["model_or_pair"], r["measure"]): r for r in csv.DictReader(source)}
    setup()
    source_history(rows, output_dir)
    source_access(rows, output_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Redraw the source-history and source-access figures.")
    parser.add_argument("--results-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    draw(args.results_dir, args.output_dir)
