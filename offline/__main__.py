import argparse
import json
from pathlib import Path

from . import evaluate


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field {key}")
        result[key] = value
    return result


parser = argparse.ArgumentParser(description="Score a single GI-Bench model offline")
parser.add_argument("input", type=Path)
args = parser.parse_args()
try:
    data = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=unique)
    print(json.dumps(evaluate(data), ensure_ascii=False, indent=2, allow_nan=False))
except (OSError, ValueError, OverflowError) as exc:
    parser.error(f"{args.input}: {exc}")
