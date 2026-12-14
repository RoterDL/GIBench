import argparse
import json
from pathlib import Path

from . import evaluate


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            parser.error("duplicate field")
        result[key] = value
    return result


parser = argparse.ArgumentParser(description="Score a single GI-Bench model offline")
parser.add_argument("input", type=Path)
args, extra = parser.parse_known_args()
if extra:
    parser.error("expected one input file")
try:
    data = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=unique)
except OSError:
    parser.error("cannot read input")
except (ValueError, RecursionError):
    parser.error("invalid UTF-8 JSON")
try:
    print(json.dumps(evaluate(data), ensure_ascii=False, indent=2, allow_nan=False))
except (UnicodeError, OverflowError):
    parser.error("invalid text or numeric range")
except ValueError as exc:
    parser.error(str(exc))
