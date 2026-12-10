"""Validate approved frozen inputs or export historical prediction records.

This command never trains or tunes models and never calculates profitability.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

from quantsight.reconstruction import (
    ReconstructionInputError,
    reconstruct_predictions,
    validate_reconstruction_inputs,
    write_reconstruction_outputs,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", required=True, help="Existing, approved SQLite cache opened read-only")
    parser.add_argument("--config", required=True, help="Frozen evaluation and artifact configuration JSON")
    parser.add_argument("--output-dir", help="New directory for prediction records; required for export mode")
    parser.add_argument("--validate-only", action="store_true", help="Check inputs without exporting prediction records")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.validate_only:
            report = validate_reconstruction_inputs(args.cache, args.config)
            print(json.dumps(report.to_dict(), indent=2, default=str))
            return 0 if report.ready else 2
        if not args.output_dir:
            raise ReconstructionInputError("--output-dir is required when exporting prediction records.")
        if Path(args.output_dir).exists():
            raise ReconstructionInputError(f"Output directory already exists; refusing to overwrite: {args.output_dir}")
        result = reconstruct_predictions(args.cache, args.config)
        output = write_reconstruction_outputs(result, args.output_dir)
        print(json.dumps({
            "ready": True,
            "output_directory": str(output),
            "prediction_count": len(result.predictions),
            "source_type": "historical_reconstruction",
            "official_evaluation_authorized": False,
        }, indent=2))
        return 0
    except (ReconstructionInputError, OSError, ValueError) as error:
        print(json.dumps({"ready": False, "errors": [str(error)]}, indent=2), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
