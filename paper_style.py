from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter

WIDTH = 7.08
COLORS = ["#0173b2", "#56b4e9", "#029e73", "#de8f05", "#d55e00"]
NEUTRAL = "#6b6b6b"
REFERENCE = "0.65"

MODELS = [
    "GPT-5.5",
    "GPT-5.4",
    "GPT-5.4-mini",
    "Claude Opus 4.8",
    "Claude Sonnet 4.6",
    "Claude Opus 5",
]
ENTITY_STYLE = {
    "GPT-5.5": {"key": "openai", "color": COLORS[0], "marker": "o"},
    "GPT-5.4": {"key": "g54", "color": COLORS[0], "marker": "^"},
    "GPT-5.4-mini": {"key": "g54m", "color": COLORS[0], "marker": "D"},
    "Claude Opus 4.8": {"key": "anthropic", "color": COLORS[2], "marker": "s"},
    "Claude Sonnet 4.6": {"key": "s46", "color": COLORS[2], "marker": "P"},
    "Claude Opus 5": {"key": "o5", "color": COLORS[2], "marker": "v"},
}
BETWEEN_STYLE = {"key": "cross_provider", "color": NEUTRAL, "marker": "D"}
KEY_TO_MODEL = {style["key"]: name for name, style in ENTITY_STYLE.items()}


def setup() -> None:
    plt.rcParams.update({
        "font.family": "Arial",
        "text.usetex": False,
        "font.size": 7,
        "axes.labelsize": 7,
        "axes.titlesize": 7,
        "xtick.labelsize": 6,
        "ytick.labelsize": 6,
        "legend.fontsize": 6,
        "legend.title_fontsize": 7,
        "axes.linewidth": 0.8,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


def style_axis(ax: plt.Axes, letter: str | None = None, title: str | None = None, letter_x: float = -0.14) -> None:
    sns.despine(ax=ax, left=False, bottom=False)
    ax.tick_params(length=0)
    if letter:
        ax.text(letter_x, 1.06, letter, transform=ax.transAxes, ha="left", va="bottom",
                fontsize=7, fontweight="bold", clip_on=False)
    if title:
        ax.text(0.5, 1.06, title, transform=ax.transAxes, ha="center", va="bottom",
                fontsize=7, fontweight="bold", clip_on=False)


def percent_axis(ax: plt.Axes, upper: float, step: float = 0.2, axis: str = "y") -> None:
    ticks = [round(step * i, 10) for i in range(int(round(upper / step)) + 1)]
    target = ax.yaxis if axis == "y" else ax.xaxis
    (ax.set_ylim if axis == "y" else ax.set_xlim)(0, upper)
    (ax.set_yticks if axis == "y" else ax.set_xticks)(ticks)
    target.set_major_formatter(PercentFormatter(1, decimals=0))


def interval_point(
    ax: plt.Axes,
    position: float,
    estimate: float,
    low: float,
    high: float,
    style: dict,
    horizontal: bool = False,
    hollow: bool = False,
    bound: tuple[float, float] | None = None,
) -> None:
    error = [[max(0.0, estimate - low)], [max(0.0, high - estimate)]]
    keywords = dict(
        fmt=style["marker"], color=style["color"], markersize=3.6, capsize=2,
        linewidth=0.8, markeredgewidth=0.8,
        markerfacecolor="white" if hollow else style["color"], zorder=3,
    )
    if horizontal:
        ax.errorbar(estimate, position, xerr=error, **keywords)
        if bound:
            ax.plot(list(bound), [position] * 2, color=style["color"], linewidth=2.4, solid_capstyle="butt", zorder=2)
    else:
        ax.errorbar(position, estimate, yerr=error, **keywords)
        if bound:
            ax.plot([position] * 2, list(bound), color=style["color"], linewidth=2.4, solid_capstyle="butt", zorder=2)


def model_handle(name: str, label: str | None = None) -> Line2D:
    style = ENTITY_STYLE[name]
    return Line2D([], [], linestyle="", marker=style["marker"], color=style["color"], markersize=3.6, label=label or name)


def save(fig: plt.Figure, name: str, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for extension in ("pdf", "png"):
        fig.savefig(output_dir / f"{name}.{extension}", dpi=300, bbox_inches="tight")
    plt.close("all")
