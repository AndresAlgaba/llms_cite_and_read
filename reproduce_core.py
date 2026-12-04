from __future__ import annotations

import argparse
import csv
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

MODELS = ['GPT-5.5', 'GPT-5.4', 'GPT-5.4-mini', 'Claude Opus 4.8', 'Claude Sonnet 4.6', 'Claude Opus 5']


def read_data(data_dir: Path, filename: str) -> list[dict[str, str]]:
    with (data_dir / filename).open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source))


def save(path: Path, fields: list[str], rows: list[list]) -> None:
    with path.open('w', encoding='utf-8', newline='') as output:
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(fields)
        writer.writerows(rows)


def bootstrap(values: list[float], seed: int, draws: int) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    draws_sorted = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return draws_sorted[int(0.025 * draws)], draws_sorted[int(0.975 * draws) - 1]


def exact_limits(events: list[int]) -> tuple[float, float]:
    weights = Counter(events)
    distribution = {0: 1}
    n = len(events)
    for _ in range(n):
        updated = Counter()
        for partial, paths in distribution.items():
            for value, frequency in weights.items():
                updated[partial + value] += paths * frequency
        distribution = updated
    mass = n ** n
    lower_rank = (mass + 39) // 40
    upper_rank = (39 * mass + 39) // 40
    cumulative = 0
    lower = upper = None
    for value, count in sorted(distribution.items()):
        cumulative += count
        if lower is None and cumulative >= lower_rank:
            lower = value / (6 * n)
        if cumulative >= upper_rank:
            upper = value / (6 * n)
            break
    assert lower is not None and upper is not None
    return lower, upper


def counts_summary(rows: list[dict[str, str]], first: str, second: str, seed: int, draws: int) -> list:
    low = []
    high = []
    first_valid = second_valid = 0
    for row in rows:
        k = int(row['task_count'])
        a, va = int(row[first + '_selected']), int(row[first + '_valid'])
        b, vb = int(row[second + '_selected']), int(row[second + '_valid'])
        if not (0 <= a <= va <= 6 and 0 <= b <= vb <= 6 and k > 0):
            raise ValueError('Invalid task response counts')
        low.extend([a - b - (6 - vb)] * k)
        high.extend([a + (6 - va) - b] * k)
        first_valid += va * k
        second_valid += vb * k
    low.sort()
    high.sort()
    mc_low = bootstrap(low, seed, draws)[0] / 6
    mc_high = bootstrap(high, seed, draws)[1] / 6
    percentages = [mean(low) / 6, mean(high) / 6, mc_low, mc_high, exact_limits(low)[0], exact_limits(high)[1]]
    return [len(low), first_valid, second_valid, *(f'{100 * x:.8f}' for x in percentages)]


def reproduce(data_dir: Path, output: Path, seed: int, draws: int) -> None:
    fields = ['tasks','first_valid','second_valid','lower_effect_pp','upper_effect_pp','mc_ci_low_pp','mc_ci_high_pp','exact_ci_low_pp','exact_ci_high_pp']
    focal = read_data(data_dir, 'focal_selection.csv')
    results = []
    for model in MODELS:
        for population in ['evaluation','all']:
            rows = [r for r in focal if r['model'] == model and (population == 'all' or r['split'] == population)]
            results.append([model,population,*counts_summary(rows, 'supplied', 'withheld', seed, draws)])
    focal_effects = results

    conditions = defaultdict(list)
    for row in read_data(data_dir, 'additional_conditions.csv'):
        conditions[row['model'],row['first_condition'],row['second_condition']].append(row)
    results = [[*key,*counts_summary(rows,'first','second',seed,draws)] for key,rows in conditions.items()]
    additional_effects = results

    rates = []
    for model in ['GPT-5.5', 'Claude Opus 4.8']:
        main_rows = [r for r in focal if r['model'] == model and r['split'] == 'evaluation']
        for condition, prefix, source in [
            ('supplied', 'supplied', main_rows),
            ('withheld', 'withheld', main_rows),
            ('all_withheld', 'first', conditions[model, 'all_withheld', 'withheld']),
            ('off_topic', 'second', conditions[model, 'supplied', 'off_topic']),
        ]:
            baseline = [dict(r, zero_selected='0', zero_valid='6') for r in source]
            summary = counts_summary(baseline, prefix, 'zero', seed, draws)
            rates.append([model, condition, summary[0], summary[1], *summary[3:]])
    rate_fields = ['model','condition','tasks','valid','lower_rate_pct','upper_rate_pct','mc_ci_low_pct','mc_ci_high_pct','exact_ci_low_pct','exact_ci_high_pct']

    profiles = defaultdict(list)
    for row in read_data(data_dir, 'task_metric_distributions.csv'):
        profiles[row['metric'],row['model_or_pair'],row['condition']].extend([float(row['task_value'])] * int(row['task_count']))
    results = []
    for key, values in profiles.items():
        low, high = bootstrap(sorted(values), seed, draws)
        results.append([*key,len(values),*(f'{100 * x:.8f}' for x in [mean(values),low,high])])
    for row in read_data(data_dir, 'observational_reference_sums.csv'):
        if row['panel'] == '3b':
            tasks = int(row['task_count'])
            percent = 100 * float(row['sum_of_task_rates']) / tasks
            results.append(['professional_reference_share', row['model_or_pair'], row['measure'],
                            tasks, f'{percent:.8f}', '', ''])
    output.mkdir(parents=True, exist_ok=True)
    save(output / 'focal_effects.csv', ['model','population',*fields], focal_effects)
    save(output / 'additional_effects.csv', ['model','first_condition','second_condition',*fields], additional_effects)
    save(output / 'focal_rates.csv', rate_fields, rates)
    save(output / 'overlap_and_coverage.csv', ['metric','model_or_pair','condition','tasks','estimate_pct','mc_ci_low_pct','mc_ci_high_pct'], results)


def main() -> None:
    parser = argparse.ArgumentParser(description='Recompute reported comparisons from anonymous task summaries.')
    parser.add_argument('--data-dir', type=Path, required=True, help='Directory containing the companion analysis tables.')
    parser.add_argument('--output-dir', type=Path, required=True, help='Directory for the four result CSV files.')
    parser.add_argument('--seed', type=int, default=20260908)
    parser.add_argument('--draws', type=int, default=10000)
    args = parser.parse_args()
    if args.draws < 1000:
        parser.error('--draws must be at least 1000')
    data_dir = args.data_dir.resolve()
    output_dir = args.output_dir.resolve()
    print(f'Data directory: {data_dir}\nOutput directory: {output_dir}\nSeed: {args.seed}\nBootstrap draws: {args.draws}')
    try:
        reproduce(data_dir, output_dir, args.seed, args.draws)
    except (OSError, ValueError) as error:
        parser.exit(1, f'{parser.prog}: {error}\n')


if __name__ == '__main__':
    main()
