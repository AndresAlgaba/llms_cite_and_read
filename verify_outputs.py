import argparse
from hashlib import sha256
from pathlib import Path


def verify_outputs(output_dir: Path, reference: Path) -> None:
    expected = {}
    for line in reference.read_text(encoding="utf-8").splitlines():
        digest, filename = line.split("  ", 1)
        expected[filename] = digest

    actual = {entry.name for entry in output_dir.iterdir()}
    missing = expected.keys() - actual
    unexpected = actual - expected.keys()
    errors = [f"Missing output: {name}" for name in sorted(missing)]
    errors.extend(f"Unexpected output: {name}" for name in sorted(unexpected))
    for filename in sorted(expected.keys() & actual):
        path = output_dir / filename
        if not path.is_file() or path.is_symlink():
            errors.append(f"Expected a regular file: {filename}")
        elif sha256(path.read_bytes()).hexdigest() != expected[filename]:
            errors.append(f"Fingerprint differs: {filename}")
    if errors:
        raise ValueError("\n".join(errors))


def main() -> None:
    parser = argparse.ArgumentParser(description="Check the default outputs against reference SHA-256 fingerprints.")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    reference = Path(__file__).resolve().with_name("reference") / "output-sha256.txt"
    try:
        verify_outputs(args.output_dir, reference)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print("All output files match the reference fingerprints.")


if __name__ == "__main__":
    main()
