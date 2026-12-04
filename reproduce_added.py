import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_rows(path: Path, header: tuple[str, ...], rows: list[tuple]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def added_sources(data_dir: Path, output_dir: Path) -> None:
    profiles = []
    pooled = defaultdict(list)
    for row in read_rows(data_dir / "added_source_profiles.csv"):
        model, condition = row["model"], row["condition"]
        selected, appearances, count = (int(row[key]) for key in ("selected", "appearances", "source_count"))
        if not (0 <= selected <= appearances == 6 and count > 0):
            raise ValueError("Invalid added-source count profile")
        profiles.append((model, condition, selected, appearances, count, f"{100 * selected / appearances:.8f}"))
        pooled[model, condition].append((selected, appearances, count))
    totals = []
    for (model, condition), group in pooled.items():
        sources = sum(count for _, _, count in group)
        selected = sum(n * count for n, _, count in group)
        appearances = sum(d * count for _, d, count in group)
        if sources != 13:
            raise ValueError("Figure A3 requires thirteen added sources per model and condition")
        totals.append((model, condition, sources, selected, appearances, f"{100 * selected / appearances:.8f}"))
    write_rows(output_dir / "added_source_rates.csv",
               ("model", "condition", "selected", "appearances", "source_count", "rate_pct"), profiles)
    write_rows(output_dir / "added_source_pooled.csv",
               ("model", "condition", "sources", "selected", "appearances", "rate_pct"), totals)


def inventory(data_dir: Path, output_dir: Path) -> None:
    measures = ("lag_months", "bibliography_entries", "references_2022_2026", "references_2021",
                "references_2020_or_earlier", "references_undated")
    inventory_rows = sorted(read_rows(data_dir / "task_inventory.csv"), key=lambda row: row["task_id"])
    if [row["task_id"] for row in inventory_rows] != [f"T{i:02d}" for i in range(1, 21)]:
        raise ValueError("Table A1 requires each manuscript task from T01 through T20 once")
    records = []
    for row in inventory_rows:
        values = tuple(int(row[measure]) for measure in measures)
        if min(values) < 0 or values[1] != sum(values[2:]):
            raise ValueError(f"Invalid inventory counts for {row['task_id']}")
        records.append((row["task_id"], *values))
    totals = tuple(sum(row[i] for row in records) for i in range(2, 7))
    write_rows(output_dir / "tableA1_task_inventory.csv", ("task_id", *measures),
               [*records, ("Total", "", *totals)])
    summaries = []
    margins = []
    for i, measure in enumerate(measures, start=1):
        values = [row[i] for row in records]
        total = "" if measure == "lag_months" else sum(values)
        summaries.append((measure, len(values), min(values), max(values), total))
        for value, count in sorted(Counter(values).items()):
            margins.append((measure, value, count, f"{100 * count / len(values):.8f}"))
    write_rows(output_dir / "task_inventory_frequencies.csv",
               ("measure", "value", "task_count", "share_of_tasks_pct"), margins)
    write_rows(output_dir / "task_inventory_summary.csv",
               ("measure", "tasks", "minimum", "maximum", "total_entries"), summaries)


def reproduce(data_dir: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    added_sources(data_dir, output_dir)
    inventory(data_dir, output_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reproduce added-source rates and task-inventory summaries.")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    reproduce(args.data_dir, args.output_dir)
