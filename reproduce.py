import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import display_tables
import observational_displays
import reproduce_added
import reproduce_core
import reproduce_selection_appendix


def reproduce(data_dir: Path, output_dir: Path, seed: int | None, draws: int) -> None:
    if output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir())):
        raise ValueError(f'Choose a new or empty results directory: {output_dir}')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir.parent) as temp:
        stage = Path(temp) / 'results'
        reproduce_core.reproduce(data_dir, stage, 20260908 if seed is None else seed, draws)
        observational_displays.reproduce(data_dir, stage, 42 if seed is None else seed, draws)
        reproduce_selection_appendix.reproduce(data_dir, stage, 20260912 if seed is None else seed, draws)
        reproduce_added.reproduce(data_dir, stage)
        display_tables.reproduce(data_dir, stage)
        stage.replace(output_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description='Reproduce the numerical results and appendix tables using anonymized inputs.')
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--seed', type=int, help='Override the seeds for the independent bootstrap simulations.')
    parser.add_argument('--draws', type=int, default=10000, help='Draws for the independent bootstrap simulations.')
    args = parser.parse_args()
    if args.draws < 1000:
        parser.error('--draws must be at least 1000')
    try:
        reproduce(args.data_dir.resolve(), args.output_dir.resolve(), args.seed, args.draws)
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
