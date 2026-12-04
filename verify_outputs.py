import argparse
from hashlib import sha256
from pathlib import Path


EXPECTED_SHA256 = {
    "added_source_pooled.csv": "495c59f0b7c29bf1ee06499d262dd97697a4090ce502ffcaff7771ef8c4862f7",
    "added_source_rates.csv": "6c5a2cbb2172e9afa10ed3bde9438049c26d5be835d836f3597554b562f1a97e",
    "additional_effects.csv": "201559cd36c0c1d6f2289118448d8a2d63511951489176f8d5cd11e6555f52bf",
    "figA2a_effect_distribution.csv": "4b718fcf2a22fad870c093a5930208fa20d6c74d49524d486aa99be0b095341d",
    "figA2a_task_effects.csv": "2080681e4e1c4cebd428c4f69f645d571580efa715a43840eb2c243556053b92",
    "figA2b_source_types.csv": "cb70e2212f6817716ba36518d65daed43855edf8d3dbf8d1fbe1582c02d92fad",
    "focal_effects.csv": "26d2d867f4c78bf72851e1902c56ae0e565dfc54f05e6d9165bdfc1ffb89e3e0",
    "focal_rates.csv": "90d5ee592cd2a69c975603d3fa62ee6baf419638eb9575f2e486e9b3e1380dd8",
    "observational_displays.csv": "a76fd1f1ef492560f4d36e67d9f7fa67c08383599959175af85af3c33a664bd9",
    "overlap_and_coverage.csv": "09d6fe6f74703c87921ec1085f4152757b891a60791af06e36cb4be788b6952f",
    "tableA1_task_inventory.csv": "490b18f89ab14ce36eae510456025260d20ebe417edb99b2f6fb85cf5213e09c",
    "tableA2_source_states.csv": "645ca6df2ab13d33166e7aaf922c12e973907d548fd39d0f869ccd93f62eea53",
    "tableA4_primary_effects.csv": "f6833d6ee44795755db63d05fa9917ba056746efc629503316df92e903d26ca4",
    "tableA5_professional_selection.csv": "782762c5caf7a287a978293a1f7b949c247c9c65e0ee540726b862e5c90bb115",
    "table_a3.csv": "a7d987d80e61d09067ebca1dfea6835d7e58b2033b83d658ea30af2ad09d222c",
    "task_inventory_frequencies.csv": "52507d78e641eca10ab541dcb802c9a56245309c9581f8b222de4c0145efc669",
    "task_inventory_summary.csv": "c1f66be813fb58e0e8cd9174f662e61b53559d0e6c040736b2e4af331b403a7d",
    "tables.html": "c35e3a75f752f2f56998fddf44453a1d123fca070fe7525554fd5c68169fef1b",
}


def verify_outputs(output_dir: Path, reference: Path | None = None) -> None:
    expected = EXPECTED_SHA256
    if reference is not None:
        pairs = (line.split("  ", 1) for line in reference.read_text(encoding="utf-8").splitlines())
        expected = {name: digest for digest, name in pairs}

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
    try:
        verify_outputs(args.output_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print("All output files match the reference fingerprints.")


if __name__ == "__main__":
    main()
