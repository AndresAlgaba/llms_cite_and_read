from __future__ import annotations

import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

MODELS = ('GPT-5.5', 'Claude Opus 4.8')
SCOPES = ('all', 'declared_2022_2026', 'declared_2021_2026_or_undated')
FIELDS = ['panel', 'model_or_pair', 'measure', 'tasks', 'estimate', 'ci_low', 'ci_high',
          'fresh_ci_low', 'fresh_ci_high', 'cited', 'observed', 'references', 'placement']


def read(path: Path) -> list[dict[str, str]]:
    with path.open(newline='') as source:
        return list(csv.DictReader(source))


def write(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open('w', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def fresh_interval(values: list[float], seed: int, draws: int) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    samples = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    result = []
    for fraction in (0.025, 0.975):
        position = (draws - 1) * fraction
        i = int(position)
        result.append(samples[i] + (position - i) * (samples[i + 1] - samples[i]))
    return result[0], result[1]


def task_distributions(data: Path) -> dict[tuple[str, str, str], list[float]]:
    profiles = defaultdict(list)
    for row in read(data / 'observational_task_profiles.csv'):
        key = (row['panel'], row['model_or_pair'], row['measure'])
        profiles[key].extend([float(row['task_value'])] * int(row['task_count']))
    panel_for_metric = {'observed_jaccard': '3a'}
    for row in read(data / 'task_metric_distributions.csv'):
        if row['metric'] in panel_for_metric:
            key = (panel_for_metric[row['metric']], row['model_or_pair'], row['condition'])
            profiles[key].extend([float(row['task_value'])] * int(row['task_count']))
    return dict(profiles)


def reference_counts(data: Path) -> dict[str, int]:
    counts = {row['year_band']: int(row['references']) for row in read(data / 'observational_reference_counts.csv')}
    return {'all': sum(counts.values()), 'declared_2022_2026': counts['declared_2022_2026'],
            'declared_2021_2026_or_undated': sum(counts[k] for k in ('declared_2021','declared_2022_2026','undated'))}


def reproduce(data_dir: Path, output_dir: Path, seed: int = 42, draws: int = 10000) -> None:
    if draws < 1000:
        raise ValueError('Use at least 1,000 whole-task resamples')
    output_dir.mkdir(parents=True, exist_ok=True)
    profiles = task_distributions(data_dir)
    sums = {}
    for row in read(data_dir / 'observational_reference_sums.csv'):
        key = (row['panel'], row['model_or_pair'], row['measure'])
        if key in sums or row['panel'] not in {'3b', '3c', 'A3'}:
            raise ValueError('Unexpected professional-reference aggregate')
        sums[key] = (float(row['sum_of_task_rates']), int(row['task_count']))
    reported = read(data_dir / 'observational_reported_intervals.csv')
    estimates = {}
    for row in reported:
        key = (row['panel'], row['model_or_pair'], row['measure'])
        low, high = float(row['reported_low']), float(row['reported_high'])
        if key in sums:
            total, n = sums[key]
            estimate = total / n
            fresh_low = fresh_high = ''
        else:
            values = sorted(profiles[key])
            n = len(values)
            estimate = mean(values)
            fresh_low, fresh_high = fresh_interval(values, seed, draws)
        if n != 20 or key in estimates:
            raise ValueError('Expected 20 tasks and one record per panel, model and measure')
        estimates[key] = dict(panel=key[0], model_or_pair=key[1], measure=key[2], tasks=n,
                              estimate=estimate, ci_low=low, ci_high=high, fresh_ci_low=fresh_low,
                              fresh_ci_high=fresh_high, placement='table' if key[0]=='A3' else 'plotted')
    if set(estimates) != set(profiles) | set(sums) or set(profiles) & set(sums):
        raise ValueError('Task distributions and reported intervals disagree')

    ref_counts = reference_counts(data_dir)
    table = []
    for scope in SCOPES:
        for model in MODELS:
            for measure in ('reviewed_search', 'reviewed_final'):
                row = estimates['3b', model, measure] if scope == 'all' else estimates['A3', model, f'{scope}_{measure}']
                table.append(dict(reference_scope=scope, references=ref_counts[scope], model=model, measure=measure,
                                  **{k: row[k] for k in ['tasks','estimate','ci_low','ci_high','fresh_ci_low','fresh_ci_high']}))
                estimates['A3',model,f'{scope}_{measure}'] = dict(row, panel='A3', measure=f'{scope}_{measure}',
                                                                references=ref_counts[scope], placement='table')
    for row in read(data_dir / 'observational_fetch_counts.csv'):
        num, den = int(row['cited']), int(row['observed'])
        key = ('A1b', 'Claude Opus 4.8', row['fetch_history'])
        estimates[key] = dict(panel=key[0], model_or_pair=key[1], measure=key[2], estimate=num / den,
                              cited=num, observed=den, placement=row['placement'])
    write(output_dir / 'observational_displays.csv', FIELDS, list(estimates.values()))
    write(output_dir / 'table_a3.csv', list(table[0]), table)


def main() -> None:
    parser = argparse.ArgumentParser(description='Recompute observational estimates and fresh intervals alongside the reported intervals.')
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--draws', type=int, default=10000)
    args = parser.parse_args()
    reproduce(args.data_dir, args.output_dir, args.seed, args.draws)


if __name__ == '__main__':
    main()
