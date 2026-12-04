from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from paper_style import ENTITY_STYLE, MODELS, REFERENCE, WIDTH, interval_point, model_handle, save, setup, style_axis

GPT = "GPT-5.5"
CLAUDE = "Claude Opus 4.8"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def draw(results_dir: Path, output_dir: Path) -> None:
    setup()
    task_rows = read_rows(results_dir / "figA2a_task_effects.csv")
    source_types = {row["model"]: row for row in read_rows(results_dir / "figA2b_source_types.csv")}

    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.7), dpi=300)

    ax = axes[0]
    openai_style = ENTITY_STYLE[GPT]
    anthropic_style = ENTITY_STYLE[CLAUDE]
    paper_tasks = sorted({row["task_id"] for row in task_rows})
    effects = {(row["task_id"], row["model"]): row for row in task_rows}
    for i, task in enumerate(paper_tasks):
        value = float(effects[task, GPT]["midpoint_pp"])
        interval_point(ax, i - 0.14, value, value, value, openai_style)
        claude = effects[task, CLAUDE]
        low = float(claude["effect_low_pp"])
        high = float(claude["effect_high_pp"])
        midpoint = float(claude["midpoint_pp"])
        if low == high:
            interval_point(ax, i + 0.14, midpoint, midpoint, midpoint, anthropic_style)
        else:
            interval_point(ax, i + 0.14, midpoint, midpoint, midpoint, anthropic_style,
                           hollow=True, bound=(low, high))
    openai_mean = float(effects[paper_tasks[0], GPT]["mean_low_pp"])
    anthropic_bound_low = float(effects[paper_tasks[0], CLAUDE]["mean_low_pp"])
    ax.axhline(openai_mean, color=openai_style["color"], linestyle="--", linewidth=0.7, zorder=1)
    ax.axhline(anthropic_bound_low, color=anthropic_style["color"], linestyle="--", linewidth=0.7, zorder=1)
    ax.set_xticks(range(len(paper_tasks)))
    ax.set_xticklabels(paper_tasks, fontsize=5)
    ax.set_xlim(-0.6, len(paper_tasks) - 0.4)
    ax.set_ylim(-6, 108)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("Task")
    ax.set_ylabel("Supplied minus withheld (percentage points)")
    ax.legend(
        handles=[model_handle(GPT), model_handle(CLAUDE)],
        frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.02),
        ncol=2, handletextpad=0.4, columnspacing=1.0,
    )
    style_axis(ax, letter="a", title="Effect of withholding the focal excerpt, by task")

    ax = axes[1]
    for i, model in enumerate(MODELS):
        row = source_types[model]
        estimate = float(row["difference_pp"])
        low = float(row["archived_ci_low_pp"])
        high = float(row["archived_ci_high_pp"])
        interval_point(ax, i, estimate, low, high, ENTITY_STYLE[model], horizontal=True)
    ax.axvline(0, color=REFERENCE, linestyle=":", linewidth=0.7, zorder=1)
    ax.set_yticks(range(len(MODELS)))
    ax.set_yticklabels(MODELS)
    ax.invert_yaxis()
    ax.set_xlim(-42, 42)
    ax.set_xticks([-40, -20, 0, 20, 40])
    ax.set_xlabel("Academic minus EU institutional (percentage points)")
    style_axis(ax, letter="b", title="Academic versus EU institutional candidates", letter_x=-0.32)

    fig.subplots_adjust(left=0.08, right=0.985, bottom=0.21, top=0.86, wspace=0.60)
    save(fig, "figA2_task_effects_types", output_dir=output_dir)
