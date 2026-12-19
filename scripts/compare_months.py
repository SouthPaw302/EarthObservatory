"""Build or reproduce the public summary from two pinned NOAA NetCDF sources."""
import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile

from earthobs.experiments import run_batch
from earthobs.monthly_comparison import MONTHS, PRESETS, build_comparison
from earthobs.simulation import canonical, sha
from scripts.run_experiments import load_qualified


def build():
    pairs = [load_qualified(month) for month in MONTHS]
    return build_comparison(
        [source for _, source in pairs],
        [run_batch(raw, source, PRESETS) for raw, source in pairs],
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    operation = p.add_mutually_exclusive_group(required=True)
    operation.add_argument("--output", type=Path)
    operation.add_argument("--verify", type=Path, help="replay and verify a downloaded JSON report")
    args = p.parse_args()
    content = canonical(build())
    if args.verify is not None:
        if args.verify.read_bytes() != content:
            raise SystemExit("Downloaded comparison does not match the pinned-source replay")
    else:
        with NamedTemporaryFile(dir=args.output.parent, delete=False) as pending:
            pending.write(content)
        Path(pending.name).replace(args.output)
    print("QUALIFIED NOAA MONTHLY RESPONSE", sha(content))


if __name__ == "__main__":
    main()
