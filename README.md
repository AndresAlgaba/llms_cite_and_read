# Source selection in language-model policy briefs

Analysis code for *Large language models cite what they can find and read*, version 1.2.0. The companion data contain anonymized counts, distributions and results from the original bootstrap simulations. You can recalculate the reported effects and recreate the empirical figures without the original briefs, reference lists, or access to a model.

## Reproduce the results

Run the following commands with Python 3.11 or later. The numerical analysis and tables use only the standard library. Choose a new or empty results folder.

```sh
python3 reproduce.py --data-dir ../source-selection-data-v1.2.0/data --output-dir results
python3 verify_outputs.py --output-dir results
```

Open `results/tables.html` to read the five appendix tables. The CSVs alongside it give the underlying values, including the six main selection effects in `focal_effects.csv` and the date-restricted estimates in `table_a3.csv`. The output checker uses SHA-256 fingerprints of a checked run with the default settings. The independently simulated intervals can be explored with `--seed` and `--draws` (minimum 1,000). The original interval summaries have their own fields. For professional-reference coverage the package includes means computable from aggregate sums and the original interval endpoints. Its independent-bootstrap columns are blank because the individual task fractions could identify a task’s bibliography size.

## Draw the figures

The plotting dependencies are separate from the numerical analysis. If needed, install them in a Python virtual environment with `python3 -m pip install -r requirements-figures.txt`. The manuscript uses Arial. Matplotlib selects a substitute if Arial is unavailable, which can change text spacing. Once the dependencies are installed, run:

```sh
python3 draw_figures.py --data-dir ../source-selection-data-v1.2.0/data --results-dir results --output-dir figures
```

The program draws Figures 3, 4, A1, A2 and A3 as vector PDFs and PNG previews. It also restores the original illustration for Figure 1 and design schematic for Figure 2 after checking their hashes. To edit the design schematic, use `fig2_design.tex` with XeLaTeX and Arial.
