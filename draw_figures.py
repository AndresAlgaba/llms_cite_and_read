import argparse
import hashlib
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import draw_added
import draw_observed
import draw_selection
import draw_selection_appendix


ARTWORK_SHA256 = {
    "fig1_concept_approved.png": "089a0b17f3f1dbf0a36c4677ff0daf0836a018ad48715d5182b7f5843e117bfb",
    "fig2_design.pdf": "ccf7e1921740c038280f439a3a792fce903c28e9d33e63dfd5c84362ad63cbd8",
}


def draw(data_dir: Path, results_dir: Path, output_dir: Path) -> None:
    if output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir())):
        raise ValueError(f'Choose a new or empty figures directory: {output_dir}')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir.parent) as temp:
        stage = Path(temp) / 'figures'
        stage.mkdir()
        for name, expected in ARTWORK_SHA256.items():
            source = data_dir / name
            if not source.is_file():
                source = data_dir.parent / 'artwork' / name
            if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
                raise ValueError(f'Artwork checksum differs: {name}')
            shutil.copyfile(source, stage / name)
        draw_observed.draw(results_dir, stage)
        draw_selection.draw(data_dir, results_dir, stage)
        draw_selection_appendix.draw(results_dir, stage)
        draw_added.draw(results_dir, stage)
        stage.replace(output_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description='Render empirical figures and restore the two study schematics.')
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--results-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    try:
        draw(args.data_dir.resolve(), args.results_dir.resolve(), args.output_dir.resolve())
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
