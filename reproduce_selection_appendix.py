from __future__ import annotations

import argparse
import csv
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_table(path: Path, fields: list[str], rows: list[list]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def pct(value: float) -> str:
    return f"{100 * value:.10f}"


def task_effects(data_dir: Path) -> tuple[list[list], list[list]]:
    rows = read_rows(data_dir / "figureA2_task_effect_numerators.csv")
    by_task = []
    distribution = []
    for model in ("Claude Opus 4.8", "GPT-5.5"):
        effects = {}
        for row in rows:
            task = row["task_id"]
            if model == "GPT-5.5":
                low = high = int(row["gpt55_net"])
            else:
                low = int(row["claude48_net_low"])
                high = int(row["claude48_net_high"])
            if task in effects or not -6 <= low <= high <= 6:
                raise ValueError(f"Invalid task-level effect for {model} in {task}")
            effects[task] = low, high
        mean_low = mean(low for low, high in effects.values()) / 6
        mean_high = mean(high for low, high in effects.values()) / 6
        for task, (low, high) in sorted(effects.items()):
            by_task.append([task, model, pct(low / 6), pct(high / 6), pct((low + high) / 12),
                            pct(mean_low), pct(mean_high)])
        for (low, high), frequency in sorted(Counter(effects.values()).items()):
            distribution.append([model, frequency, pct(low / 6), pct(high / 6), pct((low + high) / 12),
                                 pct(mean_low), pct(mean_high)])
    return by_task, distribution


def quantile(sorted_values: list[float], probability: float) -> float:
    position = probability * (len(sorted_values) - 1)
    left = int(position)
    fraction = position - left
    return sorted_values[left] + fraction * (sorted_values[left + 1] - sorted_values[left])


def task_distributions(path: Path) -> dict:
    groups = defaultdict(list)
    for row in read_rows(path):
        key = (row["panel"], row["model"], row["population"], row["condition"])
        count = int(row["task_count"])
        groups[key].extend([float(row["task_difference"])] * count)
    return {key: sorted(values) for key, values in groups.items()}


def bootstrap_interval(values: list[float], seed: int, n_draws: int) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    draws = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_draws))
    return quantile(draws, 0.025), quantile(draws, 0.975)


def holm(p_values: dict) -> dict:
    adjusted = {}
    running_max = 0.0
    for remaining, (key, p) in zip(range(len(p_values), 0, -1), sorted(p_values.items(), key=lambda item: item[1])):
        running_max = max(running_max, min(1.0, remaining * p))
        adjusted[key] = running_max
    return adjusted


def reproduce(data_dir: Path, output_dir: Path, seed: int = 20260912, draws: int = 10000) -> None:
    if draws < 1000:
        raise ValueError("Use at least 1,000 draws for the independent bootstrap.")
    by_task, focal = task_effects(data_dir)
    tasks = task_distributions(data_dir / "appendix_selection_distributions.csv")
    references = read_rows(data_dir / "appendix_selection_references.csv")
    rates = {
        (row["model"], row["population"], row["condition"]): row
        for row in read_rows(data_dir / "tableA5_group_rate_sums.csv")
    }
    source_types = []
    professional = []
    p_values = {}
    for reference in references:
        key = tuple(reference[k] for k in ("panel", "model", "population", "condition"))
        panel, model, population, condition = key
        values = tasks[key]
        sim_low, sim_high = bootstrap_interval(values, seed, draws)
        summary = [pct(mean(values)), reference["ci_low_pp"], reference["ci_high_pp"],
                   pct(sim_low), pct(sim_high)]
        if panel == "a2b":
            source_types.append([model, len(values), *summary])
        elif panel == "a5":
            group = rates[model, population, condition]
            n = int(group["tasks"])
            if n != len(values):
                raise ValueError(f"Different task counts for group means and paired differences: {key}")
            prof = float(group["professional_rate_sum"]) / n
            other = float(group["other_rate_sum"]) / n
            professional.append([model, population, condition, n, pct(prof), pct(other), *summary])
            if population == "all":
                n_draws = int(reference["bootstrap_draws"])
                tail = int(reference["smaller_tail_count"])
                p_values[model, condition] = max(1 / n_draws, 2 * tail / n_draws)
        else:
            raise ValueError(f"Unknown panel: {panel}")

    p_adjusted = holm(p_values)
    for row in professional:
        model, population, condition = row[:3]
        if population == "all":
            key = model, condition
            row.extend([f"{p_values[key]:.4f}", f"{p_adjusted[key]:.4f}"])
        else:
            row.extend(["", ""])

    output_dir.mkdir(parents=True, exist_ok=True)
    names = ["difference_pp", "archived_ci_low_pp", "archived_ci_high_pp",
             "independent_ci_low_pp", "independent_ci_high_pp"]
    write_table(output_dir / "figA2a_task_effects.csv",
                ["task_id", "model", "effect_low_pp", "effect_high_pp", "midpoint_pp",
                 "mean_low_pp", "mean_high_pp"], by_task)
    write_table(output_dir / "figA2a_effect_distribution.csv",
                ["model", "task_count", "effect_low_pp", "effect_high_pp", "midpoint_pp",
                 "mean_low_pp", "mean_high_pp"], focal)
    write_table(output_dir / "figA2b_source_types.csv", ["model", "tasks", *names], source_types)
    write_table(output_dir / "tableA5_professional_selection.csv",
                ["model", "population", "condition", "tasks", "professional_rate_pct", "other_rate_pct",
                 *names, "archived_p_two_sided", "holm_p"], professional)


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce the selection distributions in Figure A2 and Table A5.")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20260912)
    parser.add_argument("--draws", type=int, default=10000)
    args = parser.parse_args()
    print(f"Inputs: {args.data_dir.resolve()}\nOutputs: {args.output_dir.resolve()}\nIndependent bootstrap: {args.draws} draws, seed {args.seed}")
    reproduce(args.data_dir, args.output_dir, args.seed, args.draws)


if __name__ == "__main__":
    main()
