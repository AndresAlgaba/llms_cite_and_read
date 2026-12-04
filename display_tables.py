import argparse
import csv
from decimal import Decimal
from html import escape
from pathlib import Path


MODELS = ("GPT-5.5", "Claude Opus 4.8")
PRIMARY_MODELS = ("GPT-5.5", "GPT-5.4", "GPT-5.4-mini", "Claude Opus 4.8", "Claude Sonnet 4.6", "Claude Opus 5")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_csv(path: Path, fields: tuple[str, ...], rows: list[tuple]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def number(value: str, scale: int = 1) -> str:
    return f"{Decimal(value) * scale:.1f}".replace("-", "−")


def interval(low: str, high: str, scale: int = 1) -> str:
    return f"[{number(low, scale)}, {number(high, scale)}]"


def effect(low: str, high: str) -> str:
    a, b = number(low), number(high)
    return a if a == b else f"{a}–{b}"


def table(label: str, title: str, description: str, headers: list[str], rows: list[tuple],
          text_columns: tuple[int, ...], groups: tuple[tuple[str, int], ...] = ()) -> str:
    group_html = ""
    if groups:
        group_html = "<tr>" + "".join(
            f'<th colspan="{size}" scope="colgroup">{escape(name)}</th>' if name else f'<td colspan="{size}"></td>'
            for name, size in groups
        ) + "</tr>"
    columns = "".join(
        f'<th scope="col" class="{"text" if i in text_columns else "num"}">{escape(name)}</th>'
        for i, name in enumerate(headers)
    )
    body = []
    for row in rows:
        cells = []
        for i, value in enumerate(row):
            css = "text" if i in text_columns else "num"
            cells.append(f'<th class="{css}" scope="row">{escape(str(value))}</th>' if i == 0
                         else f'<td class="{css}">{escape(str(value))}</td>')
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (
        f'<section id="{label}"><h2 id="heading-{label}">Table {label}. {escape(title)}</h2>'
        f'<p>{escape(description)}</p><div class="scroll"><table aria-labelledby="heading-{label}">'
        f'<thead>{group_html}<tr>{columns}</tr></thead><tbody>{"".join(body)}</tbody></table></div></section>'
    )


def inventory(output_dir: Path) -> str:
    fields = ("task_id", "lag_months", "bibliography_entries", "references_2022_2026", "references_2021",
              "references_2020_or_earlier", "references_undated")
    rows = [tuple(row[key] for key in fields) for row in read_csv(output_dir / "tableA1_task_inventory.csv")]
    return table("A1", "Tasks, publication lags and professional bibliographies",
                 "Lag is the number of calendar months between publication of the professional document and generation "
                 "of the briefs. Year columns use the dates declared in the bibliography. Entries in the 2021 column "
                 "give a year without a month and day.",
                 ["Task", "Lag (months)", "Entries", "2022–2026", "2021", "≤ 2020", "Undated"], rows, (0,))


def states(data_dir: Path, output_dir: Path) -> str:
    fields = ("state", "recorded_evidence", "limit_of_interpretation")
    rows = [tuple(row[k] for k in fields) for row in read_csv(data_dir / "source_states.csv")]
    write_csv(output_dir / "tableA2_source_states.csv", fields, rows)
    return table("A2", "What is recorded for each source", "A source can have several states in a run. "
                 "Their order can vary. The professional reference comes from the independently written document.",
                 ["State", "Recorded evidence", "Limit of interpretation"], rows, (0, 1, 2))


def reference_years(output_dir: Path) -> str:
    records = {(r["reference_scope"], r["model"], r["measure"]): r for r in read_csv(output_dir / "table_a3.csv")}
    scopes = {"all": "All", "declared_2022_2026": "Declared 2022–2026",
              "declared_2021_2026_or_undated": "Declared 2021–2026 or undated"}
    rows = []
    for key, label in scopes.items():
        cells = []
        for model in MODELS:
            for measure in ("reviewed_search", "reviewed_final"):
                r = records[key, model, measure]
                cells.append(f'{number(r["estimate"], 100)} {interval(r["ci_low"], r["ci_high"], 100)}')
        rows.append((label, records[key, MODELS[0], "reviewed_search"]["references"], *cells))
    return table("A3", "Professional references found and cited", "Values are percentages with 95% confidence "
                 "intervals from resampling tasks. Runs are averaged within each task, and the 20 tasks receive "
                 "equal weight. Dates are the years declared in the professional bibliographies.",
                 ["Professional references", "n", "Found", "Cited", "Found", "Cited"], rows, (0,),
                 (("", 2), (MODELS[0], 2), (MODELS[1], 2)))


def primary_effects(output_dir: Path) -> str:
    records = {(r["model"], r["population"]): r for r in read_csv(output_dir / "focal_effects.csv")}
    fields = ("model", "valid_supplied", "valid_withheld", "evaluation_lower_effect_pp", "evaluation_upper_effect_pp",
              "evaluation_exact_ci_low_pp", "evaluation_exact_ci_high_pp", "all_lower_effect_pp", "all_upper_effect_pp")
    numeric = []
    formatted = []
    for model in PRIMARY_MODELS:
        r, a = records[model, "evaluation"], records[model, "all"]
        row = (model, r["first_valid"], r["second_valid"], r["lower_effect_pp"], r["upper_effect_pp"],
               r["exact_ci_low_pp"], r["exact_ci_high_pp"], a["lower_effect_pp"], a["upper_effect_pp"])
        numeric.append(row)
        formatted.append((model, f"{row[1]}/{row[2]}", effect(row[3], row[4]), interval(row[5], row[6]),
                          effect(row[7], row[8])))
    write_csv(output_dir / "tableA4_primary_effects.csv", fields, numeric)
    return table("A4", "Effect of supplying the focal excerpt", "Differences are in percentage points. Ranges give "
                 "the lower and upper estimates when a response was missing. The confidence interval covers "
                 "both estimates. Valid responses refer to the 16 evaluation tasks.",
                 ["Model", "Valid, supplied/withheld", "Difference, 16 tasks", "95% interval", "Difference, 20 tasks"],
                 formatted, (0,))


def professional_sources(output_dir: Path) -> str:
    records = {(r["population"], r["condition"], r["model"]): r
               for r in read_csv(output_dir / "tableA5_professional_selection.csv")}
    conditions = {"supplied": "All supplied", "all_withheld": "All excerpts withheld",
                  "urls_withheld": "All URLs withheld"}
    rows = []
    for population in ("all", "evaluation"):
        for condition, label in conditions.items():
            cells = []
            for model in MODELS:
                r = records[population, condition, model]
                cells.extend([number(r["professional_rate_pct"]), number(r["other_rate_pct"]),
                              f'{number(r["difference_pp"])} {interval(r["archived_ci_low_pp"], r["archived_ci_high_pp"])}'])
            rows.append((records[population, condition, MODELS[0]]["tasks"], label, *cells))
    return table("A5", "Selection of professionally cited candidates", "Professional and Other are selection rates "
                 "(%) for professionally cited candidates and the other candidates in the same tasks. Differences are "
                 "percentage points with unadjusted 95% task-bootstrap confidence intervals. The first three rows "
                 "cover all ten eligible tasks. The last three cover the eight eligible evaluation tasks.",
                 ["Tasks", "Condition", "Professional", "Other", "Difference [95% CI]", "Professional", "Other",
                  "Difference [95% CI]"], rows, (1,), (("", 2), (MODELS[0], 3), (MODELS[1], 3)))


def reproduce(data_dir: Path, output_dir: Path) -> None:
    tables = [inventory(output_dir), states(data_dir, output_dir), reference_years(output_dir),
              primary_effects(output_dir), professional_sources(output_dir)]
    style = """
    :root{font:16px/1.45 Arial,Helvetica,sans-serif;color:#20242a;background:#fff}
    *{box-sizing:border-box} body{max-width:70rem;margin:auto;padding:2.5rem clamp(1rem,4vw,3rem)}
    h1,h2{font-family:Georgia,serif;line-height:1.2;color:#182330}h1{font-size:clamp(1.7rem,3vw,2.4rem);margin:0}
    h2{font-size:1.45rem;margin:0 0 .45rem}header p{margin:.5rem 0 0}section{margin-top:2rem}
    section p{margin:0 0 .8rem;max-width:86ch;font-size:.94rem}.scroll{overflow-x:auto}
    table{width:100%;border-collapse:collapse;font-size:.88rem;border-top:2px solid #283542;border-bottom:2px solid #283542}
    thead{border-bottom:1px solid #283542}th,td{padding:.42rem .6rem;vertical-align:top}
    thead th{font-weight:600;vertical-align:bottom}th[scope=colgroup]{border-bottom:1px solid #bac3c8;text-align:center}
    tbody th{font-weight:400}.text{text-align:left}.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
    #A1 tbody tr:last-child,#A5 tbody tr:nth-child(4){border-top:1px solid #aeb9bf}
    @media print{body{padding:0;max-width:none}section{break-inside:avoid}.scroll{overflow:visible}table{font-size:8pt}h1{font-size:17pt}h2{font-size:13pt}section p{font-size:9pt}}
    """
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>Supplementary tables · Large language models cite what they can find and read</title>'
            f'<style>{style}</style></head><body><main><header><h1>Supplementary tables</h1>'
            '<p><i>Large language models cite what they can find and read</i></p></header>'
            + "\n".join(tables) + '</main></body></html>\n')
    (output_dir / "tables.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create the supplementary tables from the computed results.")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    reproduce(args.data_dir, args.output_dir)
