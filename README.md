# Source selection in language-model policy briefs

Analysis code for *Large language models cite what they can find and read*, version 1.2.0. The companion data contain anonymized counts, distributions and results from the original bootstrap simulations. You can recalculate the reported effects and recreate the empirical figures without the original briefs, reference lists, or access to a model.

## Reproduce the results

Download the companion data from Zenodo and extract the bundle. You can also save the individual files together in one folder. [Zenodo dataset, DOI 10.5281/zenodo.24842714](https://doi.org/10.5281/zenodo.24842714)

From the code directory, set `DATA_DIR` to the folder that directly contains `focal_selection.csv` and the other CSVs. In the example below, that folder is named `zenodo-data` and sits beside the code repository.

Use Python 3.11 or later and choose a new or empty results folder. The numerical analysis and tables use only the standard library.

```sh
DATA_DIR="../zenodo-data"
python3 reproduce.py --data-dir "$DATA_DIR" --output-dir results
python3 verify_outputs.py --output-dir results
```

Open `results/tables.html` to read the five appendix tables. The CSVs alongside it give the underlying values, including the six main selection effects in `focal_effects.csv` and the date-restricted estimates in `table_a3.csv`. The output checker uses SHA-256 fingerprints of a checked run with the default settings. The independently simulated intervals can be explored with `--seed` and `--draws` (minimum 1,000). The original interval summaries have their own fields. For professional-reference coverage the package includes means computable from aggregate sums and the original interval endpoints. Its independent-bootstrap columns are blank because the individual task fractions could identify a task’s bibliography size.

## Draw the figures

Keep the two downloaded artwork files (`fig1_concept_approved.png` and `fig2_design.pdf`) in the same folder as the CSVs. If you have the original structured package, set `DATA_DIR` to its `data/` folder and keep the sibling `artwork/` folder in place.

The plotting dependencies are separate from the numerical analysis. If needed, install them in a Python virtual environment with `python3 -m pip install -r requirements-figures.txt`. The manuscript uses Arial. Matplotlib selects a substitute if Arial is unavailable, which can change text spacing. Run the drawing command in the same shell, using the results generated above and a new or empty figures folder.

```sh
python3 draw_figures.py --data-dir "$DATA_DIR" --results-dir results --output-dir figures
```

The program draws Figures 3, 4, A1, A2 and A3 as vector PDFs and PNG previews. It also restores the original illustration for Figure 1 and design schematic for Figure 2 after checking their hashes. To edit the design schematic, use `fig2_design.tex` with XeLaTeX and Arial.
