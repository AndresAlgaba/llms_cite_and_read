from __future__ import annotations

import csv
from math import comb
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.transforms import blended_transform_factory

from paper_style import (
    BETWEEN_STYLE,
    ENTITY_STYLE,
    KEY_TO_MODEL,
    MODELS,
    NEUTRAL,
    REFERENCE,
    WIDTH,
    interval_point,
    percent_axis,
    save,
    setup,
    style_axis,
)


CONDITIONS_B = [
    ("supplied", "All excerpts\nsupplied"),
    ("withheld", "Focal excerpt\nwithheld"),
    ("off_topic", "Focal excerpt\noff-topic"),
    ("all_withheld", "All excerpts\nwithheld"),
]


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def interval(first: str, second: str, limits: dict[str, str]) -> dict:
    low_bound = float(first) / 100
    high_bound = float(second) / 100
    return {
        "hollow": low_bound != high_bound,
        "est": (low_bound + high_bound) / 2,
        "low": float(limits["reported_ci_low"]),
        "high": float(limits["reported_ci_high"]),
        "bound": (low_bound, high_bound) if low_bound != high_bound else None,
    }


def effect_label(data: dict) -> str:
    if data["hollow"]:
        return f"{100 * data['bound'][0]:.1f}–{100 * data['bound'][1]:.1f}"
    return f"{100 * data['est']:.1f}"


def panel_a(ax: plt.Axes, effects: dict) -> None:
    rows: list[tuple[int, dict]] = []
    for i, model in enumerate(MODELS):
        style = ENTITY_STYLE[model]
        data = effects[model]
        interval_point(
            ax,
            i,
            data["est"],
            data["low"],
            data["high"],
            style,
            horizontal=True,
            hollow=data["hollow"],
            bound=data["bound"],
        )
        rows.append((i, data))
    ax.set_yticks(range(6))
    ax.set_yticklabels(MODELS)
    ax.invert_yaxis()
    ax.set_xlim(0, 0.60)
    ax.set_xticks([0, 0.2, 0.4, 0.6])
    ax.set_xticklabels(["0", "20", "40", "60"])
    ax.set_xlabel("Supplied minus withheld (percentage points)")
    style_axis(ax, letter="a", title="Effect of withholding the focal excerpt")
    trans = blended_transform_factory(ax.transAxes, ax.transData)
    for i, data in rows:
        ax.text(
            1.03,
            i,
            effect_label(data),
            transform=trans,
            ha="left",
            va="center",
            fontsize=6,
            clip_on=False,
        )


def panel_b(ax: plt.Axes, rates: dict) -> None:
    offsets = [("openai", -0.12), ("anthropic", 0.12)]
    for key, offset in offsets:
        style = ENTITY_STYLE[KEY_TO_MODEL[key]]
        for pos, (cond, _) in enumerate(CONDITIONS_B):
            data = rates[KEY_TO_MODEL[key], cond]
            interval_point(
                ax,
                pos + offset,
                data["est"],
                data["low"],
                data["high"],
                style,
                hollow=data["hollow"],
                bound=data["bound"],
            )
    ax.axhline(0.5, color=REFERENCE, linestyle=":", linewidth=0.7)
    ax.axvline(2.5, color="0.82", linestyle="-", linewidth=0.6, zorder=0)
    ax.set_xticks(range(4))
    ax.set_xticklabels([c[1] for c in CONDITIONS_B])
    ax.set_xlim(-0.55, 3.55)
    percent_axis(ax, 1.0)
    ax.set_ylabel("Focal source selected")
    style_axis(ax, letter="b", title="Selection of the focal source")
    ax.text(
        1.0,
        0.985,
        "Nine competitors keep their excerpts",
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="top",
        fontsize=6,
        color=NEUTRAL,
    )
    handles = [
        Line2D(
            [],
            [],
            linestyle="",
            marker=ENTITY_STYLE["GPT-5.5"]["marker"],
            color=ENTITY_STYLE["GPT-5.5"]["color"],
            markersize=3.6,
            label="GPT-5.5",
        ),
        Line2D(
            [],
            [],
            linestyle="",
            marker=ENTITY_STYLE["Claude Opus 4.8"]["marker"],
            color=ENTITY_STYLE["Claude Opus 4.8"]["color"],
            markersize=3.6,
            label="Claude Opus 4.8",
        ),
    ]
    ax.legend(
        handles=handles,
        frameon=False,
        loc="upper left",
        bbox_to_anchor=(0.30, 0.90),
        fontsize=6,
    )


def panel_c(ax: plt.Axes, overlaps: dict) -> None:
    conditions = ["all_withheld", "supplied"]
    series = [
        ("GPT-5.5", "within_openai", ENTITY_STYLE["GPT-5.5"], -0.08, "GPT-5.5, repeated responses"),
        ("Claude Opus 4.8", "within_anthropic", ENTITY_STYLE["Claude Opus 4.8"], 0.08, "Claude Opus 4.8, repeated responses"),
        ("Between", "between_providers", BETWEEN_STYLE, 0.0, "Between the two models"),
    ]
    for _, field, style, offset, _ in series:
        xs: list[float] = []
        ys: list[float] = []
        for i, cond in enumerate(conditions):
            r = overlaps[field, cond]
            interval_point(ax, i + offset, r[0], r[1], r[2], style)
            xs.append(i + offset)
            ys.append(r[0])
        ax.plot(xs, ys, color=style["color"], linewidth=0.6, alpha=0.5, zorder=1)
    chance = sum(comb(5, k) ** 2 * k / (10 - k) for k in range(6)) / comb(10, 5)
    ax.axhline(chance, color=REFERENCE, linestyle=":", linewidth=0.7)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["All excerpts\nwithheld", "All excerpts\nsupplied"])
    ax.set_xlim(-0.4, 1.4)
    percent_axis(ax, 1.0)
    ax.set_ylabel("Jaccard overlap of selections")
    style_axis(ax, letter="c", title="Agreement with and without excerpts")
    handles = [
        Line2D(
            [],
            [],
            linestyle="",
            marker=s[2]["marker"],
            color=s[2]["color"],
            markersize=3.6,
            label=s[4],
        )
        for s in series
    ]
    ax.legend(
        handles=handles,
        frameon=False,
        loc="lower left",
        bbox_to_anchor=(0.00, 0.00),
        fontsize=6,
        handletextpad=0.4,
        labelspacing=0.3,
        borderpad=0.2,
        borderaxespad=0.25,
    )


def panel_d(ax: plt.Axes, agreement: dict) -> None:
    matrix = np.array([[agreement[frozenset((a, b))] for b in MODELS] for a in MODELS])
    sns.heatmap(
        100 * matrix,
        vmin=35,
        vmax=100,
        cmap="Blues",
        annot=True,
        fmt=".1f",
        cbar=False,
        linewidths=0.4,
        linecolor="white",
        square=True,
        xticklabels=MODELS,
        yticklabels=MODELS,
        annot_kws={"fontsize": 6},
        ax=ax,
    )
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    plt.setp(ax.get_yticklabels(), rotation=0)
    ax.tick_params(length=0)
    style_axis(
        ax,
        letter="d",
        title="Agreement among six models, excerpts supplied",
        letter_x=-0.32,
    )


def draw(data_dir: Path, results_dir: Path, output_dir: Path) -> None:
    limits = {(r["panel"], r["series"], r["condition"]): r
              for r in read_rows(data_dir / "figure4_interval_endpoints.csv")}
    effects = {}
    for row in read_rows(results_dir / "focal_effects.csv"):
        if row["population"] == "evaluation":
            model = row["model"]
            effects[model] = interval(row["lower_effect_pp"], row["upper_effect_pp"],
                                      limits["4a", model, "supplied_minus_withheld"])
    rates = {}
    for row in read_rows(results_dir / "focal_rates.csv"):
        model, condition = row["model"], row["condition"]
        rates[model, condition] = interval(row["lower_rate_pct"], row["upper_rate_pct"],
                                           limits["4b", model, condition])
    pair_labels = {
        "GPT-5.5 / GPT-5.5": "within_openai",
        "Claude Opus 4.8 / Claude Opus 4.8": "within_anthropic",
        "GPT-5.5 / Claude Opus 4.8": "between_providers",
    }
    overlaps, agreement = {}, {}
    for row in read_rows(results_dir / "overlap_and_coverage.csv"):
        if row["metric"] != "selection_jaccard":
            continue
        pair, condition = row["model_or_pair"], row["condition"]
        value = float(row["estimate_pct"]) / 100
        if condition == "supplied":
            agreement[frozenset(pair.split(" / "))] = value
        if pair in pair_labels and condition in ("supplied", "all_withheld"):
            limit = limits["4c", pair, condition]
            overlaps[pair_labels[pair], condition] = (value, float(limit["reported_ci_low"]),
                                                       float(limit["reported_ci_high"]))
    setup()
    fig, axes = plt.subplot_mosaic(
        [["a", "b"], ["c", "d"]],
        figsize=(WIDTH, 4.9),
    )
    fig.subplots_adjust(
        left=0.11, right=0.97, bottom=0.10, top=0.91, wspace=0.60, hspace=0.45
    )
    panel_a(axes["a"], effects)
    panel_b(axes["b"], rates)
    panel_c(axes["c"], overlaps)
    panel_d(axes["d"], agreement)
    save(fig, "fig4_selection", output_dir=output_dir)

