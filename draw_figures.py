import argparse
import hashlib
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import draw_added
import draw_observed
import draw_selection
import draw_selection_appendix


def draw(data_dir: Path, results_dir: Path, output_dir: Path) -> None:
    if output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir())):
        raise ValueError(f'Choose a new or empty figures directory: {output_dir}')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    artwork = data_dir.parent / 'artwork'
    with TemporaryDirectory(dir=output_dir.parent) as temp:
        stage = Path(temp) / 'figures'
        stage.mkdir()
        reference = Path(__file__).parent / 'reference' / 'artwork-sha256.txt'
        for line in reference.read_text().splitlines():
            expected, name = line.split('  ', 1)
            source = artwork / name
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
