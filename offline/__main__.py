import argparse
import json
from pathlib import Path

from . import evaluate


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "error: invalid arguments; use --help for usage\n")


def fail(message):
    parser.exit(2, f"error: {message}\n")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail("duplicate field")
        result[key] = value
    return result


parser = SafeParser(description="Score a single GI-Bench model offline", allow_abbrev=False)
parser.add_argument("input", type=Path)
args, extra = parser.parse_known_args()
if extra:
    fail("expected one input file")
try:
    data = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=unique)
except OSError:
    fail("cannot read input")
except (ValueError, RecursionError):
    fail("invalid UTF-8 JSON")
try:
    print(json.dumps(evaluate(data), ensure_ascii=False, indent=2, allow_nan=False))
except (UnicodeError, OverflowError):
    fail("invalid text or numeric range")
except ValueError as exc:
    fail(str(exc))
